from typing import Iterable

from scrapy.http import Response
from scrapy.spiders import Spider

from locations.items import Feature


class AussieDisposalsAUSpider(Spider):
    name = "aussie_disposals_au"
    item_attributes = {"brand": "Aussie Disposals", "brand_wikidata": "Q117847729"}
    start_urls = ["https://aussiedisposals.com.au/pages/store-locations"]
    no_refs = True

    def parse(self, response: Response) -> Iterable[Feature]:

        for location in response.xpath('//*[contains(@class,"ad-store-card")]'):
            item = Feature()
            item["branch"] = location.xpath(".//h3/text()").get()
            item["addr_full"] = location.xpath(".//p/text()").get()
            item["phone"] = location.xpath('.//*[contains(@href,"tel:")]/text()').get()
            item["email"] = location.xpath('.//*[contains(@href,"mailto:")]/text()').get()
            yield item
