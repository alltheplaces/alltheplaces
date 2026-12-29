import re
from typing import Any, Iterable

import chompjs
from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider


def resolve_parameters(obj: Any, parameters: dict[str, Any]) -> Any:
    """Substitute the literals hoisted into the arguments of a minified Nuxt payload."""
    if isinstance(obj, str):
        return parameters.get(obj, obj)
    elif isinstance(obj, list):
        return [resolve_parameters(sub, parameters) for sub in obj]
    elif isinstance(obj, dict):
        return {key: resolve_parameters(value, parameters) for key, value in obj.items()}
    else:
        return obj


class TexsChickenAndBurgersUSSpider(JSONBlobSpider):
    name = "texs_chicken_and_burgers_us"
    item_attributes = {"brand": "Tex's Chicken & Burgers", "brand_wikidata": "Q107303396"}
    start_urls = ["https://eattexs.com/locations/"]

    def extract_json(self, response: TextResponse) -> list[dict]:
        nuxt_data = response.xpath("//script[starts-with(text(), 'window.__NUXT__')]/text()").get()

        parameter_names = re.search(r"function\(([\w$,]+)\)", nuxt_data).group(1).split(",")
        begin_parameter_values = nuxt_data.rfind("}}}}(") + 5
        parameter_values = chompjs.parse_js_object("[" + nuxt_data[begin_parameter_values : nuxt_data.rfind(")")] + "]")
        parameters = dict(zip(parameter_names, parameter_values))

        # Each store is an otherwise empty object passed as a function argument,
        # filled in by a comma-chained sequence of property assignments.
        objects = {}
        depth = 0
        quote = None
        segment_start = nuxt_data.index("return ") + len("return ")
        for i in range(segment_start, len(nuxt_data)):
            char = nuxt_data[i]
            if quote:
                if char == quote and nuxt_data[i - 1] != "\\":
                    quote = None
            elif char in "\"'":
                quote = char
            elif char in "[{(":
                depth += 1
            elif char in "]})":
                depth -= 1
            elif char == "," and depth == 0:
                assignment = re.match(r"(\w+)\.(\w+)=(.*)", nuxt_data[segment_start:i], re.DOTALL)
                if assignment:
                    var, prop, raw_value = assignment.groups()
                    value = resolve_parameters(chompjs.parse_js_object("[" + raw_value + "]")[0], parameters)
                    objects.setdefault(var, {})[prop] = value
                segment_start = i + 1
        return [obj for obj in objects.values() if "path" in obj]

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        item["branch"] = item.pop("name").removeprefix("Tex's Chicken & Burgers").strip("- ")
        item["street_address"] = item.pop("addr_full")
        item["website"] = response.urljoin(feature["path"])

        item["opening_hours"] = OpeningHours()
        for daily_hours in feature["hours"]:
            item["opening_hours"].add_range(daily_hours["day"], daily_hours["open"], daily_hours["close"])

        apply_category(Categories.FAST_FOOD, item)
        yield item
