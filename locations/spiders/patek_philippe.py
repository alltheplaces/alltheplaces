from typing import Any, Iterable

import chompjs
from scrapy.http import Request, Response

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.items import Feature
from locations.react_server_components import parse_rsc
from locations.structured_data_spider import StructuredDataSpider


class PatekPhilippeSpider(StructuredDataSpider):
    name = "patek_philippe"
    item_attributes = {"brand": "Patek Philippe", "brand_wikidata": "Q659096", "name": "Patek Philippe"}
    start_urls = ["https://www.patek.com/en/points-of-sale/europe"]
    wanted_types = ["Store"]
    name_is_branch = True
    drop_attributes = {"email"}
    search_for_twitter = False

    def parse(self, response: Response, **kwargs: Any) -> Iterable[Request]:
        scripts = response.xpath("//script[starts-with(text(), 'self.__next_f.push')]/text()").getall()
        rsc = "".join(s for _, s in (chompjs.parse_js_object(script) for script in scripts) if isinstance(s, str))
        for location in DictParser.get_nested_key(dict(parse_rsc(rsc.encode())), "initial"):
            if location["posType"] in ("boutique", "salon", "maison"):
                yield response.follow(location["url"], self.parse_sd, meta={"ref": location["id"]})

    def post_process_item(self, item: Feature, response: Response, ld_data: dict, **kwargs: Any) -> Iterable[Feature]:
        item["ref"] = response.meta["ref"]
        item["lat"] = item["lon"] = None  # Stored with a Google place ID, so they are Google place data
        item["branch"] = item["branch"].removeprefix("Patek Philippe ").removeprefix("Boutique ")
        if "/297517/" in (item.get("image") or ""):  # Placeholder shared by several boutiques
            item["image"] = None
        apply_category(Categories.SHOP_WATCHES, item)
        yield item
