import re
from urllib.parse import parse_qs, urljoin, urlparse

from chompjs import parse_js_object
from scrapy import Spider

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.hours import OpeningHours


class DpDoughUSSpider(Spider):
    name = "dp_dough_us"
    item_attributes = {"brand": "D.P. Dough", "brand_wikidata": "Q22008973"}
    start_urls = ["https://dpdough.com/data/stores.js"]

    def parse(self, response):
        text = re.sub(r"/\*.*?\*/", "", response.text, flags=re.S)
        for chunk in text.split("stores.push(new Store(")[1:]:
            location = parse_js_object(chunk)
            item = DictParser.parse(location)
            item["ref"] = parse_qs(urlparse(location["orderLink"]).query)["storeId"][0]
            item["branch"] = item.pop("name")
            item["street_address"] = item.pop("addr_full")
            item["website"] = urljoin("https://dpdough.com/", location["orderLink"])
            oh = OpeningHours()
            oh.add_ranges_from_string("; ".join(f"{day} {times}" for day, times in location["hours"]))
            item["opening_hours"] = oh
            apply_category(Categories.RESTAURANT, item)
            yield item
