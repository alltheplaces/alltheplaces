import json
import re
from typing import Iterable

import scrapy
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.items import Feature


class BigAppleUSSpider(scrapy.Spider):
    name = "big_apple_us"
    item_attributes = {"brand": "Big Apple", "brand_wikidata": "Q123617635"}
    start_urls = ["https://cnbrown.com/big-apple/locations/"]

    def parse(self, response: Response, **kwargs) -> Iterable[Feature | scrapy.Request]:
        markers = {}
        for marker_list in response.css(".jet-map-listing::attr(data-markers)").getall():
            for marker in json.loads(marker_list):
                markers[marker["id"]] = marker["latLang"]
        for row in response.css("#locations-all tr[data-item-object]"):
            store_id = int(row.attrib["data-item-object"])
            item = Feature()
            store_name = row.css(".jet-dynamic-table__col--storename::text").get()
            item["ref"] = store_name.split(" - ")[0]
            item["lat"] = markers[store_id]["lat"]
            item["lon"] = markers[store_id]["lng"]
            item["phone"] = row.css(".jet-dynamic-table__col--phonenumber a::text").get()
            address = row.css(".jet-dynamic-table__col--address::text").get().strip()
            item["addr_full"] = address
            if match := re.match(r"^(.*),\s*([A-Za-z ]+?),?\s+(\d{5})$", address):
                parts = match.group(1).split(", ")
                # Some addresses have no comma before the town, so it can't be told apart from the street
                if len(parts) > 1 and not parts[-1].startswith("Ste "):
                    item["street_address"] = parts[0]
                    item["city"] = parts[-1]
                item["state"] = match.group(2)
                item["postcode"] = match.group(3)
            apply_category(Categories.SHOP_CONVENIENCE, item)
            yield item
        yield from response.follow_all(response.css('a[href*="locations-all"]::attr(href)').getall(), self.parse)
