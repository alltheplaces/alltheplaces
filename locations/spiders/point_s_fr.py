from typing import Any, AsyncIterator, Iterable

from scrapy import Request
from scrapy.http import JsonRequest, Response

from locations.categories import Categories, apply_category
from locations.hours import DAYS, OpeningHours
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider


class PointSFRSpider(JSONBlobSpider):
    name = "point_s_fr"
    item_attributes = {"brand": "Point S", "brand_wikidata": "Q3393358"}

    async def start(self) -> AsyncIterator[Request]:
        yield Request("https://www.points.fr/wp-json/points/v1/centre-directory")

    def parse(self, response: Response, **kwargs: Any) -> Any:
        features = response.json()
        for i in range(0, len(features), 20):
            chunk = features[i : i + 20]
            ids = ",".join(str(feature["postId"]) for feature in chunk)
            yield JsonRequest(
                f"https://www.points.fr/wp-json/points/v1/centre-details?ids={ids}",
                callback=self.parse_details,
                cb_kwargs={"features": chunk},
            )

    def parse_details(self, response: Response, features: list[dict], **kwargs: Any) -> Any:
        details = {detail["postId"]: detail for detail in response.json()}
        for feature in features:
            detail = details.get(feature["postId"], {})
            feature["postcode"] = detail.get("zipcode")
            feature["city"] = detail.get("city")
            feature["email"] = detail.get("email")
        yield from self.parse_feature_array(response, features)

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        item["branch"] = item.pop("name", None)
        item["addr_full"] = ", ".join(filter(None, map(str.strip, feature["address"].split("<br>"))))
        item["website"] = feature.get("permalink")

        if hours := feature.get("hours"):
            try:
                item["opening_hours"] = self.parse_opening_hours(hours)
            except Exception as e:
                self.logger.warning(f"Failed to parse opening hours: {e}")
                self.crawler.stats.inc_value("atp/hours/failed")

        apply_category(Categories.SHOP_CAR_REPAIR, item)
        yield item

    @staticmethod
    def parse_opening_hours(hours: dict) -> OpeningHours:
        oh = OpeningHours()
        for index, day in enumerate(DAYS, start=1):
            minutes = hours.get(str(index))
            if not minutes:
                oh.set_closed(day)
                continue
            for start, end in zip(minutes[::2], minutes[1::2]):
                if end <= start:
                    continue
                oh.add_range(day, f"{start // 60:02d}:{start % 60:02d}", f"{end // 60:02d}:{end % 60:02d}")
        return oh
