from typing import Any, AsyncIterator, Iterable

import scrapy
from scrapy.http import JsonRequest, Response

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.hours import OpeningHours
from locations.items import Feature
from locations.pipelines.address_clean_up import merge_address_lines


class StructubeCASpider(scrapy.Spider):
    name = "structube_ca"
    item_attributes = {"brand": "Structube", "brand_wikidata": "Q17022054"}
    # robots.txt disallows */graphql, which is the only path serving store data.
    custom_settings = {"ROBOTSTXT_OBEY": False}

    async def start(self) -> AsyncIterator[JsonRequest]:
        yield JsonRequest(
            url="https://www.structube.com/graphql",
            headers={"Store": "en_ca"},
            data={"query": """
                    {
                        absoStores(use_in_locator: true) {
                            items {
                                identifier
                                short_name
                                address1
                                address2
                                city
                                region
                                postcode
                                country_id
                                latitude
                                longitude
                                telephone
                                email
                                url_key
                                opening_hours {
                                    items {
                                        day
                                        open
                                        close
                                    }
                                }
                            }
                        }
                    }
                    """},
        )

    def parse(self, response: Response, **kwargs: Any) -> Iterable[Feature]:
        for location in response.json()["data"]["absoStores"]["items"]:
            if "Distribution Cent" in location["short_name"]:
                continue
            item = DictParser.parse(location)
            item.pop("name")
            # "Barrie - Georgian Mall", "Megastore Laval - Chomedey"
            item["branch"] = location["short_name"].split(" - ", 1)[-1]
            item["street_address"] = merge_address_lines([location["address1"], location["address2"]])
            item["website"] = "https://www.structube.com/en_ca/" + location["url_key"]
            oh = OpeningHours()
            for rule in location["opening_hours"]["items"]:
                oh.add_range(rule["day"], rule["open"], rule["close"], "%H:%M")
            item["opening_hours"] = oh
            apply_category(Categories.SHOP_FURNITURE, item)
            yield item
