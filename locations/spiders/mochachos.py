from typing import Any

from scrapy.http import Response
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature, set_planned
from locations.pipelines.address_clean_up import clean_address


class MochachosSpider(SitemapSpider):
    name = "mochachos"
    item_attributes = {
        "name": "Mochachos",
        "brand_wikidata": "Q116619117",
        "brand": "Mochachos",
    }
    allowed_domains = [
        "www.mochachos.com",
    ]
    sitemap_urls = ["https://www.mochachos.com/store-sitemap.xml"]
    sitemap_rules = [(r"/store/[-\w]+", "parse")]

    def parse(self, response: Response, **kwargs: Any) -> Any:
        address = clean_address(response.xpath('//strong[contains(text(), "Address")]/../text()').getall())
        if not address:
            return
        item = Feature()
        item["ref"] = item["website"] = response.url
        item["phone"] = "; ".join(response.xpath('//a[contains(@href, "tel:")]/@href').getall())
        if " – OPENING SOON," in address:
            address = address.replace(" – OPENING SOON,", ",")
            set_planned(item)
        item["addr_full"] = address
        item["branch"] = response.xpath('//*[@itemprop="headline"]/text()').get()
        apply_category(Categories.FAST_FOOD, item)
        yield item
