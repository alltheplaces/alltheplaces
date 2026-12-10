from typing import Any, Iterable

from scrapy.linkextractors import LinkExtractor
from scrapy.spiders import CrawlSpider, Rule

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class AesopSpider(CrawlSpider, StructuredDataSpider):
    name = "aesop"
    item_attributes = {"brand": "Aesop", "brand_wikidata": "Q4688560"}
    allowed_domains = ["www.aesop.com"]
    start_urls = ["https://www.aesop.com/stores/all"]
    # Cloudflare returns 403 to datacenter IPs
    requires_proxy = True
    rules = [
        # /stores/<country>/[<state>/]<city>/<id>.html
        Rule(LinkExtractor(allow=r"/stores/\w\w/(?:[^/]+/){1,2}[^/]+\.html$"), callback="parse_sd"),
        # Listing pages also carry their stores' structured data, including stores without their own page
        Rule(LinkExtractor(allow=r"/stores/(?:all|\w\w(?:/[^/]+){0,2})$"), callback="parse_sd", follow=True),
    ]

    def post_process_item(self, item: Feature, response: Any, ld_data: dict, **kwargs: Any) -> Iterable[Feature]:
        item["ref"] = ld_data["@id"].split("#store-")[-1]
        if item["ref"].startswith("3rd-party-stockist"):
            return
        if not response.url.endswith(".html"):
            if response.xpath(f'//a/@href[contains(., "/{item["ref"]}.html")]'):
                # Taken from the store's own page
                return
            # The listing page URL is shared by all its stores
            item["website"] = None
        item["branch"] = item.pop("name").removeprefix("Aesop ")
        apply_category(Categories.SHOP_COSMETICS, item)
        yield item
