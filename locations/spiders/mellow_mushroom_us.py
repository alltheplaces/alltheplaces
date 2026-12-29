import re
from typing import Any, AsyncIterator, Iterable

import chompjs
from scrapy import Request
from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours, sanitise_day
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


class MellowMushroomUSSpider(JSONBlobSpider):
    name = "mellow_mushroom_us"
    item_attributes = {"brand": "Mellow Mushroom", "brand_wikidata": "Q17021360"}
    start_urls = ["https://www.mellowmushroom.com/locations/"]

    async def start(self) -> AsyncIterator[Request]:
        yield Request(self.start_urls[0], callback=self.parse_locator)

    def parse_locator(self, response: TextResponse, **kwargs: Any) -> Iterable[Request]:
        yield response.follow(response.xpath('//script[contains(@src, "state.js")]/@src').get(), callback=self.parse)

    def extract_json(self, response: TextResponse) -> list[dict]:
        nuxt_data = response.text

        parameter_names = re.search(r"function\(([\w_$,]+)\)", nuxt_data).group(1).split(",")
        begin_parameter_values = nuxt_data.rfind("}}}}(") + 5
        parameter_values = chompjs.parse_js_object(
            "[" + nuxt_data[begin_parameter_values:].rstrip().removesuffix(";")[:-2] + "]"
        )
        parameters = dict(zip(parameter_names, parameter_values))

        # Locations are grouped by state and then by city under locations.all;
        # the same records are repeated under locations.catering, so stop there.
        segment_start = nuxt_data.find("locations:{all:")
        segment = nuxt_data[segment_start : nuxt_data.find("catering:", segment_start)]
        locations = []
        for city in re.finditer(r"locations:\[", segment):
            locations.extend(resolve_parameters(chompjs.parse_js_object(segment[city.end() - 1 :]), parameters))
        # Records without a store page path are ordering-platform test stores.
        return [location for location in locations if location["path"] and "/" in location["path"]]

    def pre_process_data(self, feature: dict) -> None:
        if feature.get("lat") == "null":
            feature["lat"] = feature["lng"] = None

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        item["branch"] = item.pop("name").removeprefix("Mellow Mushroom").removesuffix("Mellow Mushroom").strip(" -")
        item["street_address"] = item.pop("addr_full")
        item["website"] = f"https://www.mellowmushroom.com/locations/{feature['path']}/"

        item["opening_hours"] = OpeningHours()
        for daily_hours in feature["hours"]:
            if daily_hours.get("closed"):
                item["opening_hours"].set_closed(sanitise_day(daily_hours["day"]))
            elif daily_hours["open"]:
                item["opening_hours"].add_range(
                    sanitise_day(daily_hours["day"]), daily_hours["open"], daily_hours["close"]
                )

        apply_category(Categories.RESTAURANT, item)

        yield item
