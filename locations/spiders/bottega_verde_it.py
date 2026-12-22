from scrapy import Spider
from scrapy.http import JsonRequest

from locations.dict_parser import DictParser
from locations.hours import OpeningHours
from locations.pipelines.address_clean_up import merge_address_lines


class BottegaVerdeITSpider(Spider):
    name = "bottega_verde_it"
    item_attributes = {"brand": "Bottega Verde", "brand_wikidata": "Q894870"}
    start_urls = ["https://www.bottegaverde.com/it-it/storelocator"]

    def parse(self, response):
        # The locator API only lists stores by province
        for province in response.xpath('//a[starts-with(@href, "/it-it/storelocator/")]/@href').re(
            r"/storelocator/([^/]+)$"
        ):
            yield JsonRequest(
                f"https://www.bottegaverde.com/on/demandware.store/Sites-bv_eu-Site/it_IT/Stores-FindStores?province={province}",
                callback=self.parse_stores,
            )

    def parse_stores(self, response):
        for store in response.json()["stores"]:
            item = DictParser.parse(store)
            item["branch"] = item.pop("name")
            item["street_address"] = merge_address_lines([store["address1"], store["address2"]])
            item["website"] = store["detailPage"]
            item["opening_hours"] = OpeningHours()
            for day, times in store["hours"].items():
                if not times:
                    item["opening_hours"].set_closed(day)
                for open_time, close_time in zip(times[::2], times[1::2]):
                    item["opening_hours"].add_range(day, open_time, close_time)
            yield item
