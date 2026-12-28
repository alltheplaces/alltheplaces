from typing import Iterable

from chompjs import chompjs
from scrapy.http import Response
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.hours import DAYS, DAYS_FULL, OpeningHours
from locations.items import Feature
from locations.pipelines.address_clean_up import merge_address_lines
from locations.react_server_components import parse_rsc


class SpecsUSSpider(SitemapSpider):
    name = "specs_us"
    item_attributes = {"brand": "Spec's", "brand_wikidata": "Q7574415"}
    sitemap_urls = ["https://specsonline.com/media/sitemaps/specs/stores.xml"]
    sitemap_rules = [(r"/liquor-stores/[^/]+/[^/]+/$", "parse_store")]

    def parse_store(self, response: Response) -> Iterable[Feature]:
        scripts = response.xpath("//script[starts-with(text(), 'self.__next_f.push')]/text()").getall()
        rsc = ""
        for script in scripts:
            _, chunk = chompjs.parse_js_object(script)
            if isinstance(chunk, str):
                rsc += chunk
        store = DictParser.get_nested_key(dict(parse_rsc(rsc.encode())), "storeData")
        if store["status"] != "active":
            return
        address = store["address"]
        item = Feature()
        item["ref"] = str(store["number"])
        item["branch"] = store["name"]
        item["lat"] = address["latitude"]
        item["lon"] = address["longitude"]
        item["street_address"] = merge_address_lines([address["street"], address["street2"]])
        item["city"] = address["city"]
        item["state"] = address["provinceCode"].removeprefix("US-")
        item["postcode"] = address["postcode"]
        item["phone"] = address["phoneNumber"]
        item["email"] = address["email"]
        item["website"] = response.url
        item["extras"]["ref:google:place_id"] = address["googlePlaceId"]
        item["opening_hours"] = self.parse_hours(store["hours"])
        apply_category(Categories.SHOP_ALCOHOL, item)
        yield item

    @staticmethod
    def parse_hours(hours: dict) -> OpeningHours:
        oh = OpeningHours()
        for day, key in zip(DAYS, DAYS_FULL):
            key = key.lower()
            if hours[f"{key}Closed"]:
                oh.set_closed(day)
            else:
                oh.add_range(day, hours[f"{key}OpeningHours"][11:16], hours[f"{key}ClosingHours"][11:16], "%H:%M")
        return oh
