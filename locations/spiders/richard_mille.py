import json
import re
from collections import Counter
from typing import Any, Iterable

import chompjs
from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.items import Feature
from locations.pipelines.address_clean_up import merge_address_lines


class RichardMilleSpider(Spider):
    name = "richard_mille"
    item_attributes = {"brand": "Richard Mille", "brand_wikidata": "Q3431044"}
    start_urls = ["https://www.richardmille.com/storelocator"]

    def parse(self, response: Response, **kwargs: Any) -> Iterable[Feature]:
        nuxt = response.xpath("//script[starts-with(text(), 'window.__NUXT__')]/text()").get()
        names = re.search(r"\(function\(([^)]+)\)", nuxt).group(1).split(",")
        split = nuxt.rfind("}(")
        body, args = nuxt[nuxt.index("{") + 1 : split], re.sub(r"\)\);?$", "", nuxt[split + 2 :])
        params = dict(zip(names, chompjs.parse_js_object("[" + re.sub(r"\bArray\(\d+\)", "[]", args) + "]")))
        chunks = re.split(r"(?:^|;)[a-zA-Z_$][\w$]*\[\d+\]=", body[: body.find("return ")])[1:]
        stores = [
            chompjs.parse_js_object(
                re.sub(
                    r'"(?:\\.|[^"\\])*"|(?<![.\w$])([a-zA-Z_$][\w$]*)(?![\w$:])',
                    lambda m: json.dumps(params[m.group(1)]) if m.group(1) in params else m.group(0),
                    chunk,
                )
            )
            for chunk in chunks
        ]
        images = Counter(s["acf"]["images"][0]["url"] for s in stores if s["acf"].get("images"))
        for store in stores:
            acf = store["acf"]
            if acf["store_type"]["value"] != "store":
                continue
            item = DictParser.parse(acf)
            item["ref"] = store["id"]
            item["addr_full"] = merge_address_lines(re.split(r"<br\s*/?>|\r?\n", acf["address"]))
            item["postcode"] = acf["position"].get("post_code")
            item["country"] = acf["position"].get("country_short") or acf["country"]
            item["website"] = f"https://www.richardmille.com/storelocator/{store['slug']}"
            if (gallery := acf.get("images")) and images[gallery[0]["url"]] == 1:
                item["image"] = gallery[0]["url"]
            # Upstream opening_hours contain systematic AM/PM and +1h errors (e.g. 12:00am-8:00pm).
            apply_category(Categories.SHOP_WATCHES, item)
            yield item
