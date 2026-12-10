from typing import AsyncIterator

from scrapy.http import JsonRequest

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours
from locations.json_blob_spider import JSONBlobSpider


class AlbertCZSpider(JSONBlobSpider):
    name = "albert_cz"
    item_attributes = {"brand": "Albert", "brand_wikidata": "Q9144241"}
    start_urls = ["https://www.albert.cz/api/v1/"]

    async def start(self) -> AsyncIterator[JsonRequest]:
        for url in self.start_urls:
            yield JsonRequest(
                url,
                data={"query": """query GetStoreSearch {
                    storeSearch(lang: "en", pageSize: 5000) {
                        stores {
                            address {
                                country {
                                    isocode
                                }
                                formattedAddress
                                line1
                                phone
                                postalCode
                                town
                            }
                            description
                            openingHours {
                                groceryOpeningList {
                                    weekDay
                                    openingTime
                                    closingTime
                                    closed
                                }
                            }
                            urlName
                            geoPoint {
                                latitude
                                longitude
                            }
                        }
                    }
                }
                """},
                headers={"X-Apollo-Operation-Name": "GetStoreSearch"},
                dont_filter=True,
            )

    def extract_json(self, response):
        return response.json()["data"]["storeSearch"]["stores"]

    def post_process_item(self, item, response, location):
        item["ref"] = location["urlName"]
        item["name"] = "Albert " + location["description"]
        item["phone"] = location["address"]["phone"]
        item["website"] = "https://www.albert.cz/nase-prodejny/" + location["urlName"]
        oh = OpeningHours()
        processedDays = set()
        for hours in location["openingHours"]["groceryOpeningList"]:
            # opening hours are published for the next 14 days
            if hours["weekDay"] not in processedDays:
                if hours["closed"]:
                    oh.set_closed(hours["weekDay"])
                else:
                    oh.add_range(hours["weekDay"], hours["openingTime"], hours["closingTime"], "%d/%m/%Y %H:%M:%S")
                processedDays.add(hours["weekDay"])
        item["opening_hours"] = oh

        apply_category(Categories.SHOP_SUPERMARKET, item)

        yield item
