from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.hours import DAYS_DE, OpeningHours
from locations.structured_data_spider import StructuredDataSpider


class OpelRentDESpider(SitemapSpider, StructuredDataSpider):
    name = "opel_rent_de"
    item_attributes = {"brand": "Opel Rent", "brand_wikidata": "Q40966"}
    sitemap_urls = ["https://www.opelrent.de/sitemap.xml"]
    sitemap_rules = [(r"/mietwagen-partner/[^/]+-(\d+)/$", "parse")]
    wanted_types = ["AutoRental"]

    def post_process_item(self, item, response, ld_data, **kwargs):
        item["name"] = None

        item["opening_hours"] = OpeningHours()
        for rule in ld_data.get("openingHours", []):
            item["opening_hours"].add_ranges_from_string(rule, days=DAYS_DE)

        apply_category(Categories.CAR_RENTAL, item)

        yield item
