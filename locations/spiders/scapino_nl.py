import scrapy

from locations.dict_parser import DictParser
from locations.hours import DAYS_EN, OpeningHours


class ScapinoNLSpider(scrapy.Spider):
    name = "scapino_nl"
    item_attributes = {"brand": "Scapino", "brand_wikidata": "Q2298792"}
    start_urls = ["https://www.scapino.nl/winkels/index.pageContext.json"]

    def parse(self, response):
        for store in response.json()["pageProps"]["stores"]:
            item = DictParser.parse(store)
            item["branch"] = item.pop("name").removeprefix("Scapino ")
            item["opening_hours"] = OpeningHours()
            for hours in store["openingHours"]:
                if hours["timeFrom"] and hours["timeTo"]:
                    item["opening_hours"].add_range(
                        DAYS_EN[hours["dayOfWeek"]], hours["timeFrom"], hours["timeTo"], "%H:%M:%S"
                    )
            yield item
