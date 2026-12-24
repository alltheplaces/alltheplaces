from typing import Iterable

from locations.items import Feature
from locations.storefinders.location_cloud import LocationCloudSpider


class EdionJPSpider(LocationCloudSpider):
    name = "edion_jp"
    item_attributes = {"brand": "エディオン", "brand_wikidata": "Q11290252"}
    api_endpoint = "https://search.edion.com/e_store/api/proxy2/shop/list"
    website_formatter = "https://search.edion.com/e_store/spot/detail?code={}"

    def include_location(self, location: dict) -> bool:
        # Other categories are offices, mobile phone shops, trading card shops and event spaces
        return (
            location["categories"][0]["name"] in ("エディオン", "エディオンFC") and "【閉店】" not in location["name"]
        )

    def post_process_feature(self, item: Feature, source_feature: dict, **kwargs) -> Iterable[Feature]:
        item["branch"] = source_feature["name"].removeprefix("エディオン")
        item["phone"] = source_feature["phone"]
        item["addr_full"] = item["addr_full"].split("<link")[0]
        yield item
