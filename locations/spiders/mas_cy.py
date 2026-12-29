import re

import scrapy

from locations.categories import Categories, apply_category
from locations.items import Feature


class MasCYSpider(scrapy.Spider):
    name = "mas_cy"
    item_attributes = {"brand": "Mas", "brand_wikidata": "Q122957534"}
    start_urls = [
        "https://www.mas.com.cy/shops/",
    ]

    def parse(self, response, **kwargs):
        for district in response.xpath('//*[@class = "ca-menu"]'):
            city = district.xpath("normalize-space(./preceding-sibling::h2[1])").get()
            for store in district.xpath("./li"):
                name = re.sub(r"\s*<br\s*/?>\s*", " ", store.xpath("./@data-title").get(), flags=re.IGNORECASE)
                if "Headquarters" in name:
                    continue
                item = Feature()
                item["name"] = name
                item["ref"] = store.xpath("./@id").get()
                item["lat"], item["lon"] = store.xpath("./@data-latlon").get().split(",")
                item["phone"] = store.xpath("./@data-phone").get()
                item["addr_full"] = store.xpath("./@data-address").get()
                item["city"] = city
                apply_category(Categories.SHOP_SUPERMARKET, item)
                yield item
