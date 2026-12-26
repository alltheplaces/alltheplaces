import json
from typing import Any, Iterable

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.hours import OpeningHours
from locations.items import Feature


class FpJourneSpider(Spider):
    name = "fp_journe"
    item_attributes = {"brand": "F.P.Journe", "brand_wikidata": "Q21820596", "name": "F.P.Journe"}
    drop_attributes = {"email"}
    start_urls = ["https://www.fpjourne.com/boutiques"]

    def parse(self, response: Response, **kwargs: Any) -> Iterable[Feature]:
        script = response.xpath("//script[contains(text(), '__SSR_STATIC_PROPS__')]/text()").get()
        for shop in json.loads(script.split("=", 1)[1].rstrip(";\n"))["props"]["shops"]:
            if shop["type"] != "Shop":
                continue
            # Merged so that the clean geocoded parts win over the hand-typed contact ones
            item = DictParser.parse(
                shop["contact"] | (shop["location"].get("components") or {}) | shop["location"]["coordinates"]
            )
            item["ref"] = shop["slug"]
            item["branch"] = shop["name"]
            item["postcode"] = (shop["location"].get("components") or {}).get("postalCode")
            item["street_address"] = shop["contact"]["address"]
            item["addr_full"] = None
            item["website"] = response.urljoin(f"/boutiques/{shop['slug']}")
            item["opening_hours"] = OpeningHours()
            for block in shop["openingHours"]:
                for child in block["children"]:
                    # "09:30 - 12:30 and 14:00 - 18:00"
                    item["opening_hours"].add_ranges_from_string(child["text"].replace(" and ", ", "))
            apply_category(Categories.SHOP_WATCHES, item)
            yield item
