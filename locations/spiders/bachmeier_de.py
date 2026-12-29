from typing import Iterable

from scrapy import Selector
from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import DAYS_DE, OpeningHours
from locations.items import Feature
from locations.storefinders.wp_store_locator import WPStoreLocatorSpider


class BachmeierDESpider(WPStoreLocatorSpider):
    name = "bachmeier_de"
    item_attributes = {"brand": "Bachmeier", "brand_wikidata": "Q106823498"}
    allowed_domains = ["www.bachmeier.de"]
    iseadgg_countries_list = ["DE"]
    search_radius = 50
    max_results = 100
    days = DAYS_DE
    drop_attributes = {"email"}

    def pre_process_data(self, feature: dict) -> None:
        if not feature["zip"].strip() and feature["city"].strip()[:5].isdigit():
            feature["zip"] = feature["city"].strip()[:5]
            feature["city"] = feature["city"].strip()[5:].strip()

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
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
