import re
from typing import Iterable

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.items import Feature


class MultivlaaiNLSpider(Spider):
    name = "multivlaai_nl"
    item_attributes = {"brand": "MultiVlaai", "brand_wikidata": "Q5439846"}
    allowed_domains = ["www.multivlaai.nl"]
    start_urls = ["https://www.multivlaai.nl/vestigingen"]

    def parse(self, response: Response) -> Iterable[Feature]:
        stores = {}
        for match in re.finditer(
            r'\{storelocatorid:(\d+),lat:([\d.]+),lng:([\d.]+),address:"([^"]*)",storeurl:"([^"]*)",name:"([^"]*)",storeimage:"[^"]*",contact:"([^"]*)"\}',
            response.text,
        ):
            stores[match.group(1)] = match
        for match in stores.values():
            item = Feature()
            item["ref"] = match.group(1)
            item["lat"] = match.group(2)
            item["lon"] = match.group(3)
            street, city, postcode = match.group(4).split(",</br> ")
            item["street_address"] = street
            item["city"] = city.title()
            item["postcode"] = postcode.removeprefix("Nederland. - ")
            item["branch"] = match.group(6).removeprefix("MultiVlaai ")
            if phone := re.search(r"<p>([^<]+)</p>", match.group(7)):
                item["phone"] = phone.group(1)
            item["website"] = match.group(5)
            apply_category(Categories.SHOP_PASTRY, item)
            yield item
