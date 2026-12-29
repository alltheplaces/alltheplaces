import json
from typing import Any, Iterable

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.items import Feature


class VomarNLSpider(Spider):
    """Spider for Vomar supermarkets in the Netherlands.
    Closes #9086
    """

    name = "vomar_nl"
    item_attributes = {"brand": "Vomar", "brand_wikidata": "Q3202837"}
    start_urls = ["https://www.vomar.nl/winkels"]

    def parse(self, response: Response, **kwargs: Any) -> Iterable[Feature]:
        # The store list is in the Nuxt payload: a flat array where object values are indices into it.
        data = json.loads(response.xpath('//script[@id="__NUXT_DATA__"]/text()').get())
        for entry in data:
            if not isinstance(entry, dict) or "slug" not in entry or "zipcode" not in entry:
                continue
            store = {key: data[value] for key, value in entry.items()}

            item = DictParser.parse(store)
            item["ref"] = store["number"]
            item["name"] = None
            item["street_address"] = item.pop("street")
            item["website"] = response.urljoin("/winkels/" + store["slug"])

            apply_category(Categories.SHOP_SUPERMARKET, item)
            yield item
