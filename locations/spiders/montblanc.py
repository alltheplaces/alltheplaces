from typing import Any, AsyncIterator
from urllib.parse import quote

from scrapy import Spider
from scrapy.http import JsonRequest, Response

from locations.dict_parser import DictParser


class MontblancSpider(Spider):
    name = "montblanc"
    item_attributes = {"brand": "Montblanc", "brand_wikidata": "Q142691"}

    async def start(self) -> AsyncIterator[JsonRequest]:
        yield JsonRequest(
            url="https://stores.montblanc.com/graphql",
            data={"query": """
                query PublicBoutiques {
                    publicBoutiques {
                        id
                        latitude
                        longitude
                        defaultName
                        seoName
                        phone
                        email
                        fax
                        city {
                            continent {
                                defaultName
                            }
                            country {
                                defaultName
                            }
                        }
                        openTimes {
                            endDay
                            endTime
                            startDay
                            startTime
                        }
                        state {
                            defaultName
                        }
                        type {
                            defaultName
                        }
                    }
                }"""},
        )

    def parse(self, response: Response, **kwargs: Any) -> Any:
        for location in response.json()["data"]["publicBoutiques"]:
            if (location.get("type") or {}).get("defaultName") not in ["Boutique", "Outlet"]:
                continue

            item = DictParser.parse(location)
            item["branch"] = location["defaultName"]
            item["city"] = None
            city = location.get("city") or {}
            item["state"] = (location.get("state") or {}).get("defaultName")
            item["country"] = (city.get("country") or {}).get("defaultName")
            continent = quote((city.get("continent") or {}).get("defaultName", ""))
            country = quote((city.get("country") or {}).get("defaultName", ""))
            item["website"] = "https://stores.montblanc.com/storelocator/{}/{}/{}".format(
                continent, country, location["seoName"]
            )

            yield item
