from typing import AsyncIterator, Iterable

from scrapy.http import JsonRequest, Response

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider
from locations.pipelines.address_clean_up import merge_address_lines


class DecimasSpider(JSONBlobSpider):
    name = "decimas"
    item_attributes = {"brand": "Decimas", "brand_wikidata": "Q107262020"}
    locations_key = ["data", "storesList"]
    custom_settings = {"ROBOTSTXT_OBEY": False}

    async def start(self) -> AsyncIterator[JsonRequest]:
        yield JsonRequest(
            url="https://www.decimas.com/graphql",
            data={
                "query": """
                    query storesList($lat: Float!, $lng: Float!, $magentoStoreId: Int!, $searchRadiusKm: Int, $limit: Int) {
                        storesList(lat: $lat, lng: $lng, magentoStoreId: $magentoStoreId, searchRadiusKm: $searchRadiusKm, limit: $limit) {
                            id
                            name
                            city
                            zip
                            phone
                            lat
                            lng
                            email
                            region
                            address1: address_1
                            address2: address_2
                            countryId: country_id
                        }
                    }""",
                "variables": {
                    "lat": 40.4168,
                    "lng": -3.7038,
                    "magentoStoreId": 5,
                    "searchRadiusKm": 10000,
                    "limit": 1000,
                },
            },
        )

    def pre_process_data(self, feature: dict) -> None:
        feature["country"] = feature.pop("countryId")
        if feature["address2"]:
            feature["address1"] = merge_address_lines([feature["address1"], feature["address2"]])

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        item["branch"] = item.pop("name").removeprefix("DECIMAS ").removeprefix("DÉCIMAS ")
        if item["country"] == "ES":
            item["postcode"] = item["postcode"].zfill(5)
        apply_category(Categories.SHOP_CLOTHES, item)
        yield item
