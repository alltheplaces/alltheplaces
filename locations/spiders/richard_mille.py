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


def resolve_parameters(obj: Any, parameters: dict[str, Any]) -> Any:
    """Substitute the literals hoisted into the arguments of a minified Nuxt payload."""
    if isinstance(obj, str):
        return parameters.get(obj, obj)
    elif isinstance(obj, list):
        return [resolve_parameters(sub, parameters) for sub in obj]
    elif isinstance(obj, dict):
        return {key: resolve_parameters(value, parameters) for key, value in obj.items()}
    return obj


class RichardMilleSpider(Spider):
    name = "richard_mille"
    item_attributes = {"brand": "Richard Mille", "brand_wikidata": "Q3431044", "name": "Richard Mille"}
    start_urls = ["https://www.richardmille.com/storelocator"]

    def parse(self, response: Response, **kwargs: Any) -> Iterable[Feature]:
        nuxt = response.xpath("//script[starts-with(text(), 'window.__NUXT__')]/text()").get()
        names = re.search(r"\(function\(([^)]+)\)", nuxt).group(1).split(",")
        split = nuxt.rfind("}(")
        body, args = nuxt[nuxt.index("{") + 1 : split], re.sub(r"\)\);?$", "", nuxt[split + 2 :])
        params = dict(zip(names, chompjs.parse_js_object("[" + re.sub(r"\bArray\(\d+\)", "[]", args) + "]")))
        chunks = re.split(r"(?:^|;)[a-zA-Z_$][\w$]*\[\d+\]=", body[: body.find("return ")])[1:]
        stores = [resolve_parameters(chompjs.parse_js_object(chunk), params) for chunk in chunks]
        images = Counter(store["acf"]["images"][0]["url"] for store in stores if store["acf"].get("images"))
        for store in stores:
            acf = store["acf"]
            if acf["store_type"]["value"] != "store":
                continue
            item = DictParser.parse(acf)
            item["ref"] = store["id"]
            item["branch"] = item.pop("name").removeprefix("Richard Mille ").removeprefix("RICHARD MILLE ")
            item["addr_full"] = merge_address_lines(re.split(r"<br\s*/?>|\r?\n", acf["address"]))
            item["postcode"] = acf["position"].get("post_code")
            if country := acf["position"].get("country_short"):
                item["country"] = country
            item["website"] = f"https://www.richardmille.com/storelocator/{store['slug']}"
            if (gallery := acf.get("images")) and images[gallery[0]["url"]] == 1:
                item["image"] = gallery[0]["url"]
            # Opening hours in the source have systematic AM/PM errors, such as 12:00am-8:00pm
            apply_category(Categories.SHOP_WATCHES, item)
            yield item
