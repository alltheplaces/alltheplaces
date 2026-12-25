from typing import Iterable

from scrapy.http import TextResponse
from scrapy.linkextractors import LinkExtractor
from scrapy.spiders import CrawlSpider, Rule

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class BinInnNZSpider(CrawlSpider, StructuredDataSpider):
    name = "bin_inn_nz"
    item_attributes = {"brand": "Bin Inn", "brand_wikidata": "Q110524077"}
    allowed_domains = ["www.bininn.co.nz"]
    start_urls = ["https://www.bininn.co.nz/store-locations"]
    rules = [
        Rule(
            LinkExtractor(
                allow=r"/(auckland|bayofplenty|canterbury|coromandel|hawkesbay|manawatuwanganui|marlborough|nelson|northland|otago|taranaki|tasman|waikato|wellington)/"
            ),
            callback="parse_sd",
        )
    ]
    wanted_types = ["GroceryStore"]

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item["ref"] = response.url.rstrip("/").split("/")[-1]
        item["branch"] = item.pop("name").removeprefix("Bin Inn ")
        if item.get("city"):
            item["city"] = item["city"].split(",")[0]
        item["image"] = None
        apply_category(Categories.SHOP_SUPERMARKET, item)
        yield item
