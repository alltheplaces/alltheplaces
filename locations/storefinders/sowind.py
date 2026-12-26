import json
from typing import Any, Iterable

import chompjs
from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.hours import DAYS_FROM_SUNDAY, OpeningHours
from locations.items import Feature
from locations.pipelines.address_clean_up import merge_address_lines
from locations.react_server_components import parse_rsc


class SowindSpider(Spider):
    """
    Watch brands of the Sowind Group share one Next.js platform. The store list gives boutiques and
    multi-brand dealers the same type, so boutiques are told apart by name.
    """

    item_attributes: dict[str, str]

    def parse(self, response: Response, **kwargs: Any) -> Iterable[Feature]:
        scripts = response.xpath("//script[starts-with(text(), 'self.__next_f.push')]/text()").getall()
        rsc = "".join(s for _, s in (chompjs.parse_js_object(script) for script in scripts) if isinstance(s, str))
        brand = self.item_attributes["brand"]
        for store in DictParser.get_nested_key(dict(parse_rsc(rsc.encode())), "listStores"):
            if (
                store["location_type"] != "POS"
                or not store["name"].startswith(brand)
                or "Boutique" not in store["name"]
            ):
                continue
            item = DictParser.parse(store)
            item["ref"] = store["store_uid"]
            item["branch"] = item.pop("name").removeprefix(brand).split("Boutique", 1)[1].strip(" -") or None
            item["street_address"] = merge_address_lines([store["street1"], store["street2"]])
            if item["postcode"] in ("00000", "999078"):
                item["postcode"] = None
            if store["periods"]:
                item["opening_hours"] = self.parse_opening_hours(json.loads(store["periods"]))
            apply_category(Categories.SHOP_WATCHES, item)
            yield from self.post_process_item(item, response, store)

    def parse_opening_hours(self, periods: list[dict]) -> OpeningHours:
        oh = OpeningHours()
        for period in periods:
            if close := period.get("close"):
                start = period["open"]
                oh.add_range(
                    DAYS_FROM_SUNDAY[start["day"]],
                    f'{start["hour"]:02}:{start["minute"]:02}',
                    f'{close["hour"]:02}:{close["minute"]:02}',
                )
        return oh

    def post_process_item(self, item: Feature, response: Response, store: dict) -> Iterable[Feature]:
        yield item
