from typing import Any, AsyncIterator, Iterable

from scrapy.http import JsonRequest, TextResponse

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider


class LapperreBESpider(JSONBlobSpider):
    name = "lapperre_be"
    item_attributes = {"brand": "Lapperre", "brand_wikidata": "Q126195805"}
    locations_key = ["data", "locatableStores", "stores"]

    async def start(self) -> AsyncIterator[Any]:
        yield JsonRequest(
            url="https://www.lapperre.be/apim",
            data={
                "operationName": "LocatableStoresExtended",
                "variables": {"region": "BE", "radius": 1000, "location": "brussel", "locale": "nl-be"},
                "extensions": {"clientLibrary": {"name": "@apollo/client", "version": "4.1.6"}},
                "query": """
    query LocatableStoresExtended(
        $region: DeviceRegion!
        $location: String
        $radius: Int
        $locale: String
    ) {
        locatableStores(
            region: $region
            location: $location
            radius: $radius
            locale: $locale
        ) {
            searchCenter {
                latitude
                longitude
            }

            stores {
                id
                name
                addressLine1
                addressLine2
                phone
                city
                region
                postalCode

                coordinate {
                    latitude
                    longitude
                }

                distanceKilometers
                reservationUrl
                timezone

                hours {
                    day
                    isClosed
                    openIntervals {
                        start
                        end
                    }
                }

                holidayHours {
                    day
                    isClosed
                    openIntervals {
                        start
                        end
                    }
                }
            }
        }
    }
    """,
            },
        )

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        item["branch"] = (
            item.pop("name")
            .removeprefix("World of Hearing ")
            .removeprefix("Lapperre ")
            .removeprefix("Lappperre ")
            .removeprefix("hoorcentrum ")
        )
        item["lat"] = feature.get("coordinate").get("latitude")
        item["lon"] = feature.get("coordinate").get("longitude")
        item["website"] = (
            f'https://www.lapperre.be/nl/hoorcentrum/{item["state"].lower().replace(" ","-")}/{item["city"].lower().replace(" ","-")}/{item["street_address"].lower().replace(" ","-")}_s_{item["ref"].lower()}/'
        )
        oh = OpeningHours()
        for rule in feature["hours"]:
            if rule["isClosed"]:
                oh.set_closed(rule["day"])
            else:
                for time in rule["openIntervals"]:
                    oh.add_range(rule["day"], time["start"], time["end"])
        item["opening_hours"] = oh

        apply_category(Categories.SHOP_HEARING_AIDS, item)
        yield item
