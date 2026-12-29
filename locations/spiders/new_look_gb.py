from typing import AsyncIterator, Iterable

from scrapy.http import JsonRequest, TextResponse

from locations.categories import Categories, apply_category
from locations.geo import country_iseadgg_centroids
from locations.hours import OpeningHours
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider
from locations.spiders.tesco_gb import TescoGBSpider, set_located_in


class NewLookGBSpider(JSONBlobSpider):
    name = "new_look_gb"
    item_attributes = {"brand": "New Look", "brand_wikidata": "Q12063852"}
    locations_key = ["data", "results"]

    # Skip the sitemap + structured data approach: crawling store pages triggers PerimeterX bot detection.
    async def start(self) -> AsyncIterator[JsonRequest]:
        for lat, long in country_iseadgg_centroids(["GB"], 24):
            yield JsonRequest(
                url=f"https://www.newlook.com/uk/json/store-finder/getStores.json?latitude={lat}&longitude={long}",
            )

    def pre_process_data(self, feature: dict) -> None:
        feature.update(feature.pop("address", {}))

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        if "-closed-" in item["website"].lower():
            return
        item["ref"] = feature["code"]
        item.pop("name", None)
        item["website"] = response.urljoin(item["website"]).replace(".com/store/", ".com/uk/store/")

        if "-tesco-" in item["website"].lower():
            set_located_in(TescoGBSpider.TESCO, item)

        hours = (feature.get("openingHours") or {}).get("weekDayOpeningList", [])
        try:
            item["opening_hours"] = self.parse_opening_hours(hours)
        except Exception as e:
            self.logger.warning(f"Failed to parse opening hours: {hours}, error: {e}")

        apply_category(Categories.SHOP_CLOTHES, item)
        yield item

    def parse_opening_hours(self, rules: list[dict]) -> OpeningHours:
        opening_hours = OpeningHours()
        for rule in rules:
            day = rule["weekDay"]
            if rule.get("closed"):
                opening_hours.set_closed(day)
                continue
            opening_hours.add_range(day, rule["openingTime"]["formattedHour"], rule["closingTime"]["formattedHour"])
        return opening_hours
