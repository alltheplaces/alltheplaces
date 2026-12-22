import re
from typing import Any

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser


class ChickenStreetSpider(Spider):
    name = "chicken_street"
    item_attributes = {"brand": "Chicken Street", "brand_wikidata": "Q124669862"}
    start_urls = ["https://restaurants.chickenstreet.fr/wp-content/uploads/ssf-wp-uploads/ssf-data.json"]
    skip_auto_cc_domain = True

    def parse(self, response: Response, **kwargs: Any) -> Any:
        for location in response.json()["item"]:
            item = DictParser.parse(location)
            item["branch"] = re.sub(r"^Chicken Street\s+", "", location["location"], flags=re.I)
            item["website"] = location["exturl"]

            apply_category(Categories.FAST_FOOD, item)
            yield item
