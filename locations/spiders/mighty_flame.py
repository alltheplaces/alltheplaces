from typing import Any, AsyncIterator, Iterable

from scrapy.http import JsonRequest, Response

from locations.categories import Categories, Fuel, apply_category, apply_yes_no
from locations.dict_parser import DictParser
from locations.items import Feature
from locations.storefinders.storerocket import StoreRocketSpider


class MightyFlameSpider(StoreRocketSpider):
    name = "mighty_flame"
    item_attributes = {"brand": "Mighty Flame"}
    storerocket_id = "MZpo67b8DN"

    async def start(self) -> AsyncIterator[JsonRequest]:
        yield JsonRequest(url=f"https://storerocket.io/api/locator/{self.storerocket_id}/legacy-bootstrap")

    def parse(self, response: Response, **kwargs: Any) -> Iterable[Feature]:
        for location in response.json()["records"]:
            item = DictParser.parse(location)
            item["street_address"] = location["address_line_1"]
            # The source name is the host store's, e.g. "Sunoco"
            item["name"] = "Mighty Flame"
            apply_category(Categories.SHOP_GAS, item)
            apply_yes_no(Fuel.LPG, item, True)
            yield item
