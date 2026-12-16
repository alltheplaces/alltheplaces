from typing import AsyncIterator, Iterable

from scrapy import Request
from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import DAYS_NL, OpeningHours, sanitise_day
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider


class PanosSpider(JSONBlobSpider):
    name = "panos"
    item_attributes = {"brand": "Panos", "brand_wikidata": "Q3384496"}
    start_urls = ["https://www.panos.be/nl/onze-winkels"]
    locations_key = ["payload", "items"]
    name_is_branch = True
    skip_auto_cc_domain = True

    async def start(self) -> AsyncIterator[Request]:
        for url in self.start_urls:
            yield Request(url, callback=self.parse_locator)

    def parse_locator(self, response: TextResponse) -> Iterable[Request]:
        yield Request(
            "https://www.panos.be/api/store?latitude=50.85034&longitude=4.35171",
            callback=self.parse,
        )

    def post_process_item(self, item: Feature, response: TextResponse, location: dict, **kwargs) -> Iterable[Feature]:
        item["ref"] = location["externalId"]
        item["branch"] = item.pop("branch").removeprefix("Panos ")
        if item.get("email"):
            item["email"] = item["email"].split("?")[0]
            if item["email"] == "info@panos.be":
                item["email"] = None

        item["opening_hours"] = OpeningHours()
        for rule in location.get("openingHours", []):
            if day := sanitise_day(rule["day"], DAYS_NL):
                start_time, end_time = rule["time"].split(" - ")
                item["opening_hours"].add_range(day, start_time, end_time)

        apply_category(Categories.FAST_FOOD, item)
        yield item
