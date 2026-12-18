import json
from typing import Any

from scrapy import Selector
from scrapy.http import Response
from scrapy.spiders import SitemapSpider

from locations.dict_parser import DictParser
from locations.hours import OpeningHours
from locations.items import set_planned


# The shop webpages do have structured data, but they do not have coordinates,
# so we need to use a different method.
class LesSchwabUSSpider(SitemapSpider):
    name = "les_schwab_us"
    item_attributes = {"brand": "Les Schwab Tire Center", "brand_wikidata": "Q6529977"}
    sitemap_urls = ["https://www.lesschwab.com/sitemap-custom-stores.xml"]
    sitemap_rules = [
        (r"^https://www.lesschwab.com/stores/[a-z]{2}$", "parse"),
    ]

    def parse(self, response: Response, **kwargs: Any) -> Any:
        stores = {
            store["id"]: store
            for store in json.loads(response.xpath('//*[contains(@class, "js-storeList")]/@data-json').get())["stores"]
        }
        for location in json.loads(response.xpath("//@data-locations").get()):
            store = stores[location["id"]]
            item = DictParser.parse(location)
            if store["noPhoneMessage"] == "Opening Soon":
                set_planned(item)
            item.pop("addr_full", None)
            if " - " in item["name"]:
                item["name"], _, item["branch"] = item["name"].partition(" - ")
            item["street_address"] = store["address1"]
            item["city"] = store["city"]
            item["state"] = store["stateCode"]
            item["postcode"] = store["postalCode"]
            item["website"] = response.urljoin(store["storeDetailsUrl"])

            oh = OpeningHours()
            for line in Selector(text=store["hours"]).xpath("//p//text()").getall():
                oh.add_ranges_from_string(line)
            item["opening_hours"] = oh

            yield item
