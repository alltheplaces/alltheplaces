import re

from scrapy import Spider

from locations.categories import Categories, apply_category
from locations.items import Feature

OPERATORS = {
    "Hijos de Luis Rodríguez, S.A.": "Q111520108",
    "Juan Fornés Fornés, S.A.": "Q111519246",
    "Luis Piña, S.A.": "Q111520769",
}


class MasymasESSpider(Spider):
    name = "masymas_es"
    item_attributes = {"brand": "masymas", "brand_wikidata": "Q6135987"}
    start_urls = ["https://www.masymas.es/layout/localizar_supermercados.php"]
    no_refs = True

    def parse(self, response, **kwargs):
        js = response.xpath('//script[contains(text(), "L.marker")]').get()
        for lat, lon, popup in re.findall(
            r"L\.marker\(\[(-?[\d.]+),\s*(-?[\d.]+)\]\);marker\d+\.bindPopup\(\"(.*?)\"\);", js
        ):
            item = Feature(lat=lat, lon=lon)
            item["street_address"] = re.search(r'punto_title\\">(.*?)</div>', popup).group(1)
            city, _, province = re.search(r'punto_desc\\">(.*?)</div>', popup).group(1).rpartition("-")
            item["city"] = city
            item["state"] = province
            if phone := re.search(r">(\d{9})<", popup):
                item["phone"] = phone.group(1)
            item["operator"] = re.search(r'">([^<>]+, S\.A\.)<a>', popup).group(1)
            item["operator_wikidata"] = OPERATORS[item["operator"]]
            apply_category(Categories.SHOP_SUPERMARKET, item)
            yield item
