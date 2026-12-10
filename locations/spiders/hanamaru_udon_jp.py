from typing import Iterable

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.location_cloud import LocationCloudSpider


class HanamaruUdonJPSpider(LocationCloudSpider):
    name = "hanamaru_udon_jp"
    item_attributes = {"brand": "はなまるうどん", "brand_wikidata": "Q11275674"}
    api_endpoint = "https://stores.hanamaruudon.com/hanamaru/api/proxy2/shop/list"
    website_formatter = "https://stores.hanamaruudon.com/hanamaru/spot/detail?code={}"

    def post_process_feature(self, item: Feature, source_feature: dict, **kwargs) -> Iterable[Feature]:
        category = source_feature["categories"][0]
        if category["code"] not in ("01", "02"):
            return  # the same tenant also lists sibling brands of the operator

        item["branch"] = source_feature["name"].removeprefix(category["name"] + " ")
        item["phone"] = f"+81 {source_feature.get('phone')}"

        apply_category(Categories.RESTAURANT, item)

        yield item
