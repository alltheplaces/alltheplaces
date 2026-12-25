import json
from typing import Any

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.hours import DAYS, DAYS_FULL, OpeningHours


class UgoSpider(Spider):
    name = "ugo"
    item_attributes = {"brand": "UGO", "brand_wikidata": "Q108126892"}
    start_urls = ["https://www.ugo.cz/cs/pobocky", "https://www.ugo.sk/sk/pobocky"]

    def parse(self, response: Response, **kwargs: Any) -> Any:
        text = response.text.replace('\\"', '"')
        features, _ = json.JSONDecoder().raw_decode(text[text.index('{"type":"FeatureCollection"') :])
        for feature in features["features"]:
            properties = feature["properties"]
            item = DictParser.parse({**properties, **feature})
            item["country"] = "CZ" if "ugo.cz" in response.url else "SK"
            item["website"] = f"{response.url}/{properties['slug']}"

            oh = OpeningHours()
            for day, day_name in zip(DAYS, DAYS_FULL):
                hours = properties["openingHoursByDay"][day_name.lower()]
                if hours["from"] == hours["to"]:
                    oh.set_closed(day)
                else:
                    oh.add_range(day, hours["from"], hours["to"], time_format="%H:%M:%S")
            item["opening_hours"] = oh

            apply_category(Categories.FAST_FOOD, item)
            yield item
