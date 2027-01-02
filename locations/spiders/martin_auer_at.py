from typing import Iterable

from scrapy import Request
from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class MartinAuerATSpider(StructuredDataSpider):
    name = "martin_auer_at"
    item_attributes = {"brand": "Martin Auer", "brand_wikidata": "Q55523880"}
    start_urls = ["https://www.martinauer.at/filialen/"]
    wanted_types = ["Bakery"]
    name_is_branch = True
    drop_attributes = {"email"}

    def parse(self, response: TextResponse) -> Iterable[Request]:
        for url in response.css("a::attr(href)").getall():
            if url.startswith("/filialen/") and url != "/filialen/":
                yield response.follow(url, callback=self.parse_sd)

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        if item.get("phone"):
            item["phone"] = item["phone"].replace(" /", "")  # PhoneCleanUpPipeline splits on "/ "
        apply_category(Categories.SHOP_BAKERY, item)
        yield item
