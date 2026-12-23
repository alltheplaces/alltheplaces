import re
from typing import Any

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.items import Feature


class KooperatifmarketTRSpider(Spider):
    name = "kooperatifmarket_tr"
    item_attributes = {"brand": "Türkiye Tarım Kredi Kooperatif Market", "brand_wikidata": "Q127328776"}
    start_urls = ["https://www.tkkoop.com.tr/json/magazalar"]

    def parse(self, response: Response, **kwargs: Any) -> Any:
        for poi in response.json():
            item = Feature()
            item["ref"] = poi["uid"]
            item["branch"] = re.sub(r"\s+", " ", poi["isim"])
            item["addr_full"] = re.sub(r"\s+", " ", poi.get("adres") or "")
            item["lat"] = float(str(poi.get("enlem")).replace(",", "."))
            item["lon"] = float(str(poi.get("boylam")).replace(",", "."))

            apply_category(Categories.SHOP_SUPERMARKET, item)
            yield item
