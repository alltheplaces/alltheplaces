from typing import AsyncIterator, Iterable

from scrapy.http import JsonRequest, TextResponse

from locations.categories import Categories, apply_category
from locations.hours import DAYS, OpeningHours
from locations.items import Feature, set_planned
from locations.json_blob_spider import JSONBlobSpider

DAY_NAMES = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]


class BirdsGBSpider(JSONBlobSpider):
    name = "birds_gb"
    item_attributes = {"brand": "Birds", "brand_wikidata": "Q63001935"}
    locations_key = ["data", "metaobjects", "nodes"]

    async def start(self) -> AsyncIterator[JsonRequest]:
        yield JsonRequest(
            url="https://birdsbakery.com/api/2023-07/graphql.json",
            headers={"X-Shopify-Storefront-Access-Token": "4c335d57156b326fe0d7e391765a1e46"},
            data={"query": """
                    {
                        metaobjects(type: "stores", first: 100) {
                            nodes {
                                handle
                                fields {
                                    key
                                    value
                                }
                            }
                        }
                    }"""},
        )

    def pre_process_data(self, feature: dict) -> None:
        fields = {field["key"]: field["value"] for field in feature.pop("fields")}
        feature.update(fields)
        feature["ref"] = feature.pop("handle")

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        item["branch"] = item.pop("name")
        if "opening_times_replacement" in feature:
            item["branch"] = item["branch"].split(" - ")[0]
            set_planned(item)
        else:
            oh = OpeningHours()
            for day, day_name in zip(DAYS, DAY_NAMES):
                if f"hours_{day_name}_open" in feature:
                    oh.add_range(day, feature[f"hours_{day_name}_open"], feature[f"hours_{day_name}_close"])
            item["opening_hours"] = oh

        item["city"] = item["branch"].rsplit(",", 1)[-1].strip()
        parts = [part.strip() for part in item.pop("addr_full").replace("\n", ",").split(",") if part.strip()]
        if parts[-1] == item["city"]:
            parts.pop()
        elif len(parts) >= 2 and parts[-2] == item["city"]:
            parts = parts[:-2]
        item["street_address"] = ", ".join(parts)

        apply_category(Categories.SHOP_BAKERY, item)
        yield item
