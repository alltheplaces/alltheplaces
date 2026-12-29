import json
import re
from typing import Iterable

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.items import Feature


class PeiWeiUSSpider(Spider):
    name = "pei_wei_us"
    item_attributes = {"brand": "Pei Wei", "brand_wikidata": "Q7160898"}
    start_urls = ["https://www.peiwei.com/locations/"]

    def parse(self, response: Response) -> Iterable[Feature]:
        locations = json.loads(re.search(r"const locations = (\[.*?\]);", response.text, re.DOTALL).group(1))
        for location in locations:
            item = Feature()
            item["ref"] = str(location["id"])
            item["lat"] = location["latitude"]
            item["lon"] = location["longitude"]
            if location["phone"]:
                item["phone"] = location["phone"]
            item["website"] = location["link"]

            match = re.search(r", ([^,]+), ([A-Z]{2}) (\d{5})", location["address"]) or re.search(
                r", ([^,]+), ([A-Z]{2}) (\d{5})", location["displaylocation"]
            )
            item["city"] = match.group(1)
            item["state"] = match.group(2)
            item["postcode"] = match.group(3)
            item["street_address"] = re.sub(
                r",?\s*" + re.escape(item["city"]) + r", " + item["state"] + r"( \d{5})?(, (USA|United States))?$",
                "",
                location["displaylocation"].strip(),
            )

            branch = re.sub(r",\s*[A-Z]{2}$", "", location["title"])
            if branch != item["city"]:
                item["branch"] = branch

            apply_category(Categories.RESTAURANT, item)
            yield item
