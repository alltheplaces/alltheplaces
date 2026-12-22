import re
from html import unescape
from typing import Any, Iterable

import chompjs
from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import DAYS, OpeningHours, sanitise_day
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


class StPierresSushiNZSpider(JSONBlobSpider):
    name = "st_pierres_sushi_nz"
    item_attributes = {"brand": "St Pierre's Sushi", "brand_wikidata": "Q111018464"}
    start_urls = ["https://www.stpierres.co.nz/stores"]
    name_is_branch = True

    def extract_json(self, response: TextResponse) -> list[dict]:
        nuxt_data = (
            response.xpath("//script[starts-with(text(), 'window.__NUXT__')]/text()")
            .get()
            .strip()
            .removesuffix(";")
            .removesuffix(")")
        )

        parameter_names = re.search(r"function\(([\w$,]+)\)", nuxt_data).group(1).split(",")
        parameter_values = chompjs.parse_js_object("[" + nuxt_data[nuxt_data.rfind("}(") + 2 : -1] + "]")
        parameters = dict(zip(parameter_names, parameter_values))

        return resolve_parameters(
            chompjs.parse_js_object(nuxt_data[nuxt_data.find("stores:") + len("stores:") :]), parameters
        )

    def pre_process_data(self, feature: dict) -> None:
        feature["city"] = feature.pop("region")["title"]

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        if embed := feature["map_embed"]:
            item["lon"] = re.search(r"!2d(-?\d+\.\d+)", embed).group(1)
            item["lat"] = re.search(r"!3d(-?\d+\.\d+)", embed).group(1)

        if feature["hour"]:
            rows = re.findall(r"<td[^>]*>(.*?)</td>\s*<td[^>]*>(.*?)</td>", feature["hour"], re.DOTALL)
            if not rows:
                rows = [
                    (m.group(1), m.group(2))
                    for line in re.sub(r"<[^>]+>", "\n", unescape(feature["hour"])).splitlines()
                    if (m := re.match(r"^\s*(.+?)\s+(\d{1,2}.*[ap]m\s*-\s*\d.*)$", line, re.IGNORECASE))
                ]
            item["opening_hours"] = OpeningHours()
            for days, times in rows:
                days = unescape(days).replace("\xa0", " ").strip()
                times = unescape(times).replace("\xa0", " ").strip()
                if days == "Drive Thru":
                    break
                if not times:
                    continue
                store_days = []
                for part in re.split(r"[,&]", days.replace("Sunay", "Sunday")):
                    part = part.strip()
                    if "-" in part:
                        start, end = (sanitise_day(day) for day in part.split("-"))
                        store_days.extend(DAYS[DAYS.index(start) : DAYS.index(end) + 1])
                    elif part:
                        store_days.append(sanitise_day(part))
                if times.lower() == "closed":
                    for day in store_days:
                        item["opening_hours"].set_closed(day)
                else:
                    open_time, close_time = times.split("-")
                    item["opening_hours"].add_days_range(
                        store_days,
                        open_time.strip(),
                        close_time.strip(),
                        time_format=["%I:%M%p", "%I.%M%p", "%I%p"],
                    )

        apply_category(Categories.RESTAURANT, item)

        yield item
