from typing import Any, AsyncIterator, Iterable

from scrapy.http import JsonRequest, TextResponse

from locations.hours import OpeningHours
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider


class LapperreBESpider(JSONBlobSpider):
    name = "lapperre_be"
    item_attributes = {"brand": "Lapperre", "brand_wikidata": "Q126195805"}
    locations_key = ["data", "locatableStores", "stores"]

    async def start(self) -> AsyncIterator[Any]:
        data = {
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
        }
        yield JsonRequest(url="https://www.lapperre.be/apim", method="POST", data=data, callback=self.parse)

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        item["lat"] = feature.get("coordinate").get("latitude")
        item["lon"] = feature.get("coordinate").get("longitude")
        item["website"] = (
            f'https://www.lapperre.be/nl/hoorcentrum/{item["state"].lower().replace(" ","-")}/{item["city"].lower().replace(" ","-")}/{item["street_address"].lower().replace(" ","-")}_s_{item["ref"].lower()}/'
        )
        oh = OpeningHours()
        for day_time in feature.get("hours"):
            day = day_time.get("day")
            if day_time["isClosed"] == True:
                oh.set_closed(day)
            else:
                for time in day_time.get("openIntervals"):
                    if time:
                        open_time = time.get("start")
                        close_time = time.get("end")
                        oh.add_range(day, open_time, close_time)
        item["opening_hours"] = oh
        yield item
