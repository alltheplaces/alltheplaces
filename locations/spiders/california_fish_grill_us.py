import re
from html import unescape
from typing import Any
from urllib.parse import parse_qs, urlparse

import chompjs
from scrapy import Selector, Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours
from locations.items import Feature
from locations.pipelines.address_clean_up import merge_address_lines


class CaliforniaFishGrillUSSpider(Spider):
    name = "california_fish_grill_us"
    item_attributes = {"brand": "California Fish Grill", "brand_wikidata": "Q55606435"}
    start_urls = ["https://www.cafishgrill.com/pages/locations"]
    custom_settings = {
        "METAREFRESH_ENABLED": False
    }  # Prevent meta refresh redirect to https://order.cafishgrill.com/selectRestaurant/

    def parse(self, response: Response, **kwargs: Any) -> Any:
        script = "".join(response.xpath('//script/text()[contains(., "storesObj.stores.push")]').getall())
        for m in re.findall(r"storesObj\.stores\.push\((\{.*?\})\);", script, re.S):
            location = chompjs.parse_js_object(m)
            item = Feature()
            restaurant_id = parse_qs(urlparse(location["url"]).query).get("restaurantId")
            item["ref"] = restaurant_id[0] if restaurant_id else location["Fcilty_nam"]
            item["branch"] = location["Fcilty_nam"]
            item["lat"] = location["Ycoord"]
            item["lon"] = location["Xcoord"]
            item["phone"] = location["Phone_number"].removeprefix("Phone:")
            item["image"] = response.urljoin(location["Image"])

            lines = [
                line.strip() for line in unescape(location["Locality"]).replace("|", "\n").split("\n") if line.strip()
            ]
            item["addr_full"] = merge_address_lines(lines)

            hours_text = " ".join(Selector(text=location["Street_add"]).xpath("//text()").getall())
            item["opening_hours"] = OpeningHours()
            item["opening_hours"].add_ranges_from_string(" ".join(hours_text.split()))

            apply_category(Categories.FAST_FOOD, item)
            item["extras"]["cuisine"] = "seafood"
            yield item
