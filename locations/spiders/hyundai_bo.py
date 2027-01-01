from typing import Iterable

import scrapy
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import DAYS_ES, DELIMITERS_ES, OpeningHours
from locations.items import Feature
from locations.spiders.hyundai_kr import HYUNDAI_SHARED_ATTRIBUTES


class HyundaiBOSpider(scrapy.Spider):
    name = "hyundai_bo"
    allowed_domains = ["www.hyundai.com.bo"]
    start_urls = ["https://www.hyundai.com.bo/sucursales/"]
    item_attributes = {**HYUNDAI_SHARED_ATTRIBUTES, "name": "Hyundai"}

    def parse(self, response: Response) -> Iterable[Feature]:
        categories = {
            "Sucursal": Categories.SHOP_CAR,
            "Servicio": Categories.SHOP_CAR_REPAIR,
            "Taller": Categories.SHOP_CAR_REPAIR,
            "Tienda": Categories.SHOP_CAR_PARTS,
        }
        for card in response.css(".tarjeta-sucursal"):
            item = Feature()
            item["branch"] = item["ref"] = card.css("h3::text").get()
            item["lat"] = card.attrib["data-lat"]
            item["lon"] = card.attrib["data-lon"]
            fields = card.css(".info-texto")
            item["addr_full"] = fields[0].xpath("text()").get()
            hours = fields[1].xpath("string(.)").get()
            if len(fields) > 2:
                item["phone"] = fields[2].xpath("text()").get().removeprefix("Telf. ")
            else:
                item["phone"] = hours.partition("Teléfono:")[2]
            oh = OpeningHours()
            oh.add_ranges_from_string(hours.replace(" y ", "-"), days=DAYS_ES, delimiters=DELIMITERS_ES)
            item["opening_hours"] = oh
            apply_category(categories[item["branch"].split()[0]], item)
            yield item
