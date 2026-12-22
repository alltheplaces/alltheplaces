from typing import Any, AsyncIterator

from scrapy import Request, Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.hours import OpeningHours
from locations.user_agents import BROWSER_DEFAULT


class TmobileUSSpider(Spider):
    name = "tmobile_us"
    item_attributes = {"brand": "T-Mobile", "brand_wikidata": "Q3511885"}
    allowed_domains = ["www.t-mobile.com"]
    custom_settings = {"ROBOTSTXT_OBEY": False, "USER_AGENT": BROWSER_DEFAULT, "DOWNLOAD_TIMEOUT": 120}

    async def start(self) -> AsyncIterator[Request]:
        yield self.get_page(1)

    def get_page(self, page: int) -> Request:
        return Request(f"https://www.t-mobile.com/stores/locator/embed/3918/data?page={page}", cb_kwargs={"page": page})

    def parse(self, response: Response, page: int, **kwargs: Any) -> Any:
        locations = response.json()["locations"]

        for location in locations["results"]:
            if location["permanentlyClosed"] or location["pendingOpening"]:
                continue
            item = DictParser.parse(location)
            if link := location["storefrontConfig"]["featuredButtonLink"]:
                item["website"] = response.urljoin(link)
                item["ref"] = link.rsplit("-", 1)[-1].upper()
            item["lat"] = location["coordinates"]["y"]
            item["lon"] = location["coordinates"]["x"]
            item["phone"] = location["phoneText"]
            item["branch"] = item.pop("name").removeprefix("T-Mobile ").removeprefix("at ")
            item["street_address"] = ", ".join(location["addressTextLines"][:-1])
            item["addr_full"] = ", ".join(location["addressTextLines"])
            item["image"] = location["imageGallery"][0]["uri"] if location["imageGallery"] else None

            item["opening_hours"] = oh = OpeningHours()
            try:
                for day, hours in location["openHours"].items():
                    if hours["isClosed"]:
                        oh.set_closed(day)
                    elif hours["open24h"]:
                        oh.add_range(day, "00:00", "24:00")
                    else:
                        for suffix in ("", "2", "3"):
                            if hours[f"startTime{suffix}"] and hours[f"endTime{suffix}"]:
                                oh.add_range(day, hours[f"startTime{suffix}"], hours[f"endTime{suffix}"])
            except (KeyError, ValueError, TypeError):
                pass

            apply_category(Categories.SHOP_MOBILE_PHONE, item)
            yield item

        if page == 1:
            for next_page in range(2, locations["total_pages"] + 1):
                yield self.get_page(next_page)
