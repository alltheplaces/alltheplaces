from typing import Any, AsyncIterator

from scrapy.http import JsonRequest, Response

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.hours import OpeningHours
from locations.playwright_spider import PlaywrightSpider
from locations.settings import DEFAULT_PLAYWRIGHT_SETTINGS
from locations.spiders.ford import FORD_SHARED_ATTRIBUTES
from locations.user_agents import BROWSER_DEFAULT


class FordDealersUSSpider(PlaywrightSpider):
    name = "ford_dealers_us"
    item_attributes = FORD_SHARED_ATTRIBUTES
    custom_settings = DEFAULT_PLAYWRIGHT_SETTINGS | {"USER_AGENT": BROWSER_DEFAULT}

    def make_requests(self, page: int) -> JsonRequest:
        return JsonRequest(
            url="https://www.ford.com/aemservices/foundation/api/dealers/search.json?country=USA",
            data={
                "sort": {"values": ["byDistance"]},
                "pagination": {"currentPage": f"{page}", "pageSize": "100", "minRequired": "0"},
                "scope": "LOCATE",
                "client": "RETAIL",
                "geoFilters": {"latitude": "38.57944", "longitude": "-121.49086", "radius": "1000", "unit": "mi"},
                "filters": {"brands": ["Ford"]},
            },
            meta={"page": page},
        )

    async def start(self) -> AsyncIterator[JsonRequest]:
        yield self.make_requests(1)

    def parse(self, response: Response, **kwargs) -> AsyncIterator[Any]:

        for dealer in response.json().get("dealers"):
            dealer.update(dealer.pop("address"))
            item = DictParser.parse(dealer)
            item["ref"] = dealer.get("code")
            if dealer.get("departments"):
                for dept, hours_data in dealer.get("departments").items():
                    if dept == "sales":
                        sales_item = item.deepcopy()
                        sales_item["ref"] = "{}-sales".format(sales_item["ref"])
                        sales_item["opening_hours"] = self.parse_hours(hours_data.get("hours"))
                        apply_category(Categories.SHOP_CAR, sales_item)
                        yield sales_item
                    if dept == "service":
                        service_item = item.deepcopy()
                        service_item["ref"] = "{}-services".format(service_item["ref"])
                        service_item["opening_hours"] = self.parse_hours(hours_data.get("hours"))
                        apply_category(Categories.SHOP_CAR_REPAIR, service_item)
                        yield service_item
                    if dept == "parts":
                        spare_parts_item = item.deepcopy()
                        spare_parts_item["ref"] = "{}-spare_parts".format(spare_parts_item["ref"])
                        spare_parts_item["opening_hours"] = self.parse_hours(hours_data.get("hours"))
                        apply_category(Categories.SHOP_CAR_PARTS, spare_parts_item)
                        yield spare_parts_item
            else:
                apply_category(Categories.SHOP_CAR, item)
                yield item

        if response.meta.get("page") <= response.json().get("pagination").get("totalPages"):
            yield self.make_requests(response.meta.get("page") + 1)

    def parse_hours(self, hours: list[dict]) -> OpeningHours | None:
        try:
            oh = OpeningHours()
            for day_time in hours:
                day = day_time["day"]
                if day_time.get("isClosed"):
                    oh.set_closed(day)
                else:
                    oh.add_range(
                        day=day,
                        open_time=day_time.get("open"),
                        close_time=day_time.get("close"),
                        time_format="%I:%M %p",
                    )
            return oh
        except Exception as e:
            self.logger.warning("Error parsing {} {}".format(hours, e))
