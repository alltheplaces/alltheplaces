import chompjs
from scrapy.http import Response
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.pipelines.address_clean_up import merge_address_lines
from locations.structured_data_spider import StructuredDataSpider


class BricomanSpider(SitemapSpider, StructuredDataSpider):
    name = "bricoman"
    BRANDS = {
        "FR": {"brand": "Tecnomat", "brand_wikidata": "Q111716870", "name": "Tecnomat"},
        "PL": {"brand": "Bricoman", "brand_wikidata": "Q2925142"},
    }
    sitemap_urls = ["https://www.tecnomat.fr/sitemap-store1.xml", "https://www.bricoman.pl/sitemap-store1.xml"]
    wanted_types = ["LocalBusiness"]
    name_is_branch = True
    time_format = "%H:%M:%S"
    search_for_facebook = False
    drop_attributes = {"image"}
    # DataDome blocks the store pages without a proxy, and bans the project user agent even through it.
    requires_proxy = True
    custom_settings = {"USER_AGENT": None}

    def post_process_item(self, item: Feature, response: Response, ld_data: dict, **kwargs):
        store = chompjs.parse_js_object(
            response.xpath('//script[contains(., "window.store_hours_and_contact")]/text()').get()
        )
        item["ref"] = store["storeResourceId"]
        # JSON-LD streetAddress drops addressLine4 (street, zone or motorway exit).
        item["street_address"] = merge_address_lines(
            [store["address"]["addressLine2"], store["address"].get("addressLine4")]
        )
        item["postcode"] = store["address"]["zipCode"]
        item["email"] = store["email"]
        item.update(self.BRANDS[item["country"]])
        apply_category(Categories.SHOP_DOITYOURSELF, item)
        yield item
