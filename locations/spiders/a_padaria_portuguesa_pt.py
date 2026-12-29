import re

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Extras, apply_yes_no
from locations.hours import DAYS, DAYS_WEEKDAY, DAYS_WEEKEND, OpeningHours
from locations.items import Feature
from locations.pipelines.address_clean_up import merge_address_lines


class APadariaPortuguesaPTSpider(Spider):
    name = "a_padaria_portuguesa_pt"
    item_attributes = {"brand": "A Padaria Portuguesa", "brand_wikidata": "Q113951278"}
    start_urls = ["https://apadariaportuguesa.pt/lojas/"]

    def parse(self, response: Response, **kwargs):
        for store in response.xpath('//ul[@id="lojas-list"]/li'):
            item = Feature()
            item["ref"] = store.xpath("@id").get().removeprefix("loja_")
            item["branch"] = store.xpath('normalize-space(div[@class="title"])').get()
            item["lat"] = store.xpath("@data-marker-lat").get()
            item["lon"] = store.xpath("@data-marker-lng").get()
            item["addr_full"] = merge_address_lines(store.xpath('div[@class="address"]/a/text()').getall())
            item["phone"] = store.xpath('div[@class="tel"]/a/text()').get()

            item["opening_hours"] = OpeningHours()
            lines = [line for line in store.xpath('div[@class="time"]/text()').getall() if re.search(r"\d:\d\d", line)]
            for line in lines:
                if "sábado" in line or "semana" in line:
                    days = DAYS_WEEKEND
                elif len(lines) > 1:
                    days = DAYS_WEEKDAY
                else:
                    days = DAYS
                for open_time, close_time in re.findall(r"(\d{1,2}:\d\d)\s*-+\s*(\d{1,2}:\d\d)", line):
                    item["opening_hours"].add_days_range(days, open_time, close_time)

            tags = store.xpath(".//@data-term-slug").getall()
            apply_yes_no(Extras.BABY_CHANGING_TABLE, item, "fraldario" in tags)
            apply_yes_no(Extras.WHEELCHAIR, item, "acessibilidade" in tags)

            yield item
