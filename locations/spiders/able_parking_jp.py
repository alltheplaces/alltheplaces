from typing import Iterable

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.location_cloud import LocationCloudSpider


class AbleParkingJPSpider(LocationCloudSpider):
    name = "able_parking_jp"
    item_attributes = {"brand": "エイブルパーキング", "brand_wikidata": "Q135286679"}
    api_endpoint = "https://map.ableparking.co.jp/abp/api/proxy2/shop/list"
    website_formatter = "https://map.ableparking.co.jp/abp/spot/detail?code={}"

    def post_process_feature(self, item: Feature, source_feature: dict, **kwargs) -> Iterable[Feature]:
        item["branch"] = source_feature["name"].removeprefix("エイブルパーキング")
        if any(category["code"] == "04" for category in source_feature.get("categories", [])):
            apply_category(Categories.BICYCLE_PARKING, item)
        else:
            apply_category(Categories.PARKING, item)
        yield item
