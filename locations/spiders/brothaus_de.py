import re
from typing import Iterable

from scrapy import Request
from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import DAYS_DE, OpeningHours, sanitise_day
from locations.items import Feature
from locations.storefinders.wp_store_locator import WPStoreLocatorSpider


class BrothausDESpider(WPStoreLocatorSpider):
    name = "brothaus_de"
    item_attributes = {"brand": "BrotHaus", "brand_wikidata": "Q26951425"}
    allowed_domains = ["brot-haus.de"]
    start_urls = ["https://brot-haus.de/wp/wp-admin/admin-ajax.php?action=store_search&autoload=1"]

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        item["website"] = feature["permalink"]
        apply_category(Categories.SHOP_BAKERY, item)
        yield Request(url=item["website"], callback=self.parse_store_page, meta={"item": item})

    def parse_store_page(self, response: TextResponse) -> Iterable[Feature]:
        item = response.meta["item"]
        oh = OpeningHours()
        for row in response.xpath('//table[@class="tw-opening-hours"]//tr'):
            if not (day := sanitise_day(row.xpath("th/text()").get(), DAYS_DE)):
                continue
            hours = row.xpath("td//text()").get("").strip()
            if hours.lower() == "geschlossen":
                oh.set_closed(day)
            else:
                for start, end in re.findall(r"(\d{1,2}:\d{2})\s*[-–]\s*(\d{1,2}:\d{2})", hours):
                    oh.add_range(day, start, end)
        item["opening_hours"] = oh
        yield item
