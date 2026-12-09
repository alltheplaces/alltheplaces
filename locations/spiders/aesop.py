from typing import Any, Iterable

from scrapy.linkextractors import LinkExtractor
from scrapy.spiders import CrawlSpider, Rule

from locations.camoufox_spider import CamoufoxSpider
from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.settings import DEFAULT_CAMOUFOX_SETTINGS_FOR_CLOUDFLARE_TURNSTILE
from locations.structured_data_spider import StructuredDataSpider


class AesopSpider(CrawlSpider, StructuredDataSpider, CamoufoxSpider):
    name = "aesop"
    item_attributes = {"brand": "Aesop", "brand_wikidata": "Q4688560"}
    allowed_domains = ["www.aesop.com"]
    start_urls = ["https://www.aesop.com/stores/all"]
    # Cloudflare challenges plain requests from some networks; the browser lets the challenge clear on its own
    custom_settings = DEFAULT_CAMOUFOX_SETTINGS_FOR_CLOUDFLARE_TURNSTILE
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
