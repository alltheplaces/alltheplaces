from typing import Any

from scrapy.http import Response
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.google_url import extract_google_position
from locations.items import Feature
from locations.spiders.spar_aspiag import SPAR_SHARED_ATTRIBUTES

SPAR_STORE_FORMATS = {
    "SPAR EXPRESS": ("Spar Express", Categories.SHOP_CONVENIENCE),
    "EUROSPAR": ("Eurospar", Categories.SHOP_SUPERMARKET),
    "SPAR NATURAL": ("Spar Natural", Categories.SHOP_CONVENIENCE),
    "SPAR CITY": ("Spar City", Categories.SHOP_CONVENIENCE),
    "SPAR": ("Spar", Categories.SHOP_CONVENIENCE),
}


class SparGranCanariaESSpider(SitemapSpider):
    # SPAR stores in Spain are split into different regions, each with its own site/locator (see https://spar.es/supermercados-spar/).
    # This spider covers Gran Canaria only.
    name = "spar_gran_canaria_es"
    item_attributes = SPAR_SHARED_ATTRIBUTES
    sitemap_urls = ["https://spargrancanaria.es/tiendas-sitemap.xml"]
    sitemap_rules = [("/tiendas/", "parse")]

    def parse(self, response: Response, **kwargs: Any) -> Any:
        title = response.xpath('//meta[@property="og:title"]/@content').get("").split("|")[0].strip()
        if "SPAR " not in title:
            return
        item = Feature()
        item["ref"] = item["website"] = response.url
        item["street_address"] = response.xpath('//*[@class="add"]/text()').get()
        item["postcode"] = response.xpath('//*[@class="cod-pos"]/text()').get()
        item["city"] = response.xpath('//*[@class="localidad"]/text()').get()
        item["phone"] = response.xpath('//*[@class="inf"][contains(text(), "TLF:")]/text()').get()
        extract_google_position(item, response)

        for store_type in SPAR_STORE_FORMATS:
            if store_type in title:
                item["branch"] = title.split(store_type)[1].strip()
                item["name"], category = SPAR_STORE_FORMATS[store_type]
                apply_category(category, item)
                break

        yield item
