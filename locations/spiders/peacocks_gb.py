from scrapy import Selector, Spider

from locations.dict_parser import DictParser
from locations.hours import OpeningHours


class PeacocksGBSpider(Spider):
    name = "peacocks_gb"
    item_attributes = {"brand": "Peacocks", "brand_wikidata": "Q7157762"}
    start_urls = [
        "https://www.peacocks.co.uk/on/demandware.store/Sites-peacocks-Site/default/Stores-FindStores?radius=1000&lat=51.5072178&long=-0.1275862",
    ]

    def parse(self, response, **kwargs):
        for store in response.json()["stores"]:
            item = DictParser.parse(store)
            item["website"] = store["storeDetailsURL"]
            item["branch"] = item.pop("name").removeprefix("PEACOCKS ")

            cells = Selector(text=store["storeHours"]).xpath('//*[@class="store-hours"]//td/text()').getall()
            oh = OpeningHours()
            oh.add_ranges_from_string(" ".join(cells))
            # A day it can't read (8.330AM) would otherwise read as closed
            if len(oh.day_hours) + len(oh.days_closed) == len(cells) // 2:
                item["opening_hours"] = oh

            yield item
