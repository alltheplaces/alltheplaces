import json
import re
from typing import Iterable

from scrapy.http import Response
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.hours import OpeningHours
from locations.items import Feature


class TrueValueUSSpider(SitemapSpider):
    name = "true_value_us"
    item_attributes = {"brand": "True Value", "brand_wikidata": "Q7847545"}
    sitemap_urls = ["https://www.truevalue.com/en.sitemap.find-a-store-sitemap.xml"]
    sitemap_rules = [(r"/find-a-store/[^/]+/\d+-[^/]+/?$", "parse_store")]

    def parse_store(self, response: Response) -> Iterable[Feature]:
        data = json.loads(response.xpath("//@data-storeinfo").get())
        item = DictParser.parse(data)
        item["ref"] = data["member_number"]
        item["website"] = response.url

        hours = OpeningHours()
        for entry in data.get("opening_hours") or []:
            time = (entry.get("hours") or "").strip()
            if not time:
                continue
            if time.upper() == "CLOSED":
                hours.set_closed(entry["day"])
            else:
                start, end = re.split(r"\s*[-–—]\s*", time, maxsplit=1)
                hours.add_range(entry["day"], start, end, time_format="%I:%M %p")
        item["opening_hours"] = hours

        apply_category(Categories.SHOP_HARDWARE, item)
        yield item
