import re
from typing import Iterable

from scrapy import Selector
from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import DAYS_DE, OpeningHours
from locations.items import Feature
from locations.storefinders.wp_store_locator import WPStoreLocatorSpider


class SandersBackstubeDESpider(WPStoreLocatorSpider):
    name = "sanders_backstube_de"
    item_attributes = {"brand_wikidata": "Q66207337", "brand": "sander's backstube"}
    allowed_domains = [
        "sanders-backstube.de",
    ]
    start_urls = [
        "https://sanders-backstube.de/wp-admin/admin-ajax.php?action=store_search&lat=51.16&lng=10.45&max_results=1000&search_radius=1000&autoload=1"
    ]
    days = DAYS_DE

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        # "sander’s backstube Schöppenstedt | Im Rewe Markt"
        if match := re.match(r"sander\S?s backstube (.+?)(?: \| Im Rewe Markt)?$", item.get("name") or ""):
            item.pop("name")
            item["branch"] = match.group(1)
            if "Im Rewe Markt" in feature["store"]:
                item["located_in"] = "Rewe"
                item["located_in_wikidata"] = "Q16968817"
        # "0531 / 6803429"
        if phone := feature.get("phone"):
            item["phone"] = phone.replace(" / ", "/")
        apply_category(Categories.SHOP_BAKERY, item)
        yield item

    def parse_opening_hours(self, feature: dict, days: dict) -> OpeningHours:
        oh = OpeningHours()
        for row in Selector(text=feature.get("hours") or "").xpath("//tr"):
            day = days.get(row.xpath("normalize-space(td[1])").get())
            if not day:
                continue
            ranges = row.xpath('.//span[@class="wpsl-time-range"]')
            if not ranges:
                oh.set_closed(day)
            for time_range in ranges:
                oh.add_range(day, *time_range.xpath("time/@datetime").getall())
        return oh
