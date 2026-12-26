from urllib.parse import urlparse

from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.structured_data_spider import StructuredDataSpider


class AutoSecuriteFRSpider(SitemapSpider, StructuredDataSpider):
    name = "auto_securite_fr"
    item_attributes = {"brand": "Auto Sécurité", "brand_wikidata": "Q110603508"}
    sitemap_urls = ["https://centre-controle-technique.autosecurite.com/sitemap1.xml"]
    wanted_types = ["AutomotiveBusiness"]
    drop_attributes = {"facebook"}

    def sitemap_filter(self, entries):
        for entry in entries:
            if len([p for p in urlparse(entry["loc"]).path.split("/") if p]) == 4:
                yield entry

    def post_process_item(self, item, response, ld_data, **kwargs):
        item["ref"] = urlparse(response.url).path.strip("/")
        apply_category(Categories.VEHICLE_INSPECTION, item)
        yield item
