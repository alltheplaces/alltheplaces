from datetime import date, timedelta
from typing import AsyncIterator, Iterable

from scrapy.http import FormRequest, Request, TextResponse

from locations.categories import Categories, apply_category
from locations.hours import DAYS_SE, OpeningHours
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider


class ErikshjalpenSESpider(JSONBlobSpider):
    name = "erikshjalpen_se"
    item_attributes = {
        "name": "Erikshjälpen Second Hand",
        "brand": "Erikshjälpen Second Hand",
        "brand_wikidata": "Q10487741",
    }
    allowed_domains = ["erikshjalpen.se"]
    locations_key = "coordinates"

    async def start(self) -> AsyncIterator[FormRequest]:
        yield FormRequest(
            "https://erikshjalpen.se/wp/wp-admin/admin-ajax.php",
            formdata={"action": "load_store_map", "offset": "0", "steps": "-1"},
        )

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Request]:
        # The Norwegian stores have another name, M&E Second Hand.
        if feature["country_short"] != "SE":
            return

        item["ref"] = feature["url"].rstrip("/").rsplit("/", 1)[-1]
        item["branch"] = feature["title"]
        item.pop("name")
        apply_category(Categories.SHOP_SECOND_HAND, item)

        # Hours are published per week. Look a few weeks ahead, since the current week can have holiday closures.
        year, week, _ = (date.today() + timedelta(weeks=4)).isocalendar()
        yield Request(
            f"{feature['url']}?week={week}&week_year={year}",
            callback=self.parse_opening_hours,
            cb_kwargs={"item": item},
        )

    def parse_opening_hours(self, response: TextResponse, item: Feature) -> Iterable[Feature]:
        oh = OpeningHours()
        for rule in response.xpath('//div[contains(@class, "dates visit")]//div[contains(@class, "day-wrapper")]'):
            day = rule.xpath('./span[@class="day"]/text()').get("")
            hours = rule.xpath('./span[@class="hours"]/text()').get("")
            oh.add_ranges_from_string(f"{day} {hours}", days=DAYS_SE, closed=["stängt"])
        # A week with every day closed has no schedule entered yet.
        if any(oh.day_hours.values()):
            item["opening_hours"] = oh
        yield item
