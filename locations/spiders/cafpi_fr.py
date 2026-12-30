import re

from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.structured_data_spider import StructuredDataSpider


class CafpiFRSpider(SitemapSpider, StructuredDataSpider):
    name = "cafpi_fr"
    # NSI only covers mainland France, so name is set here for the overseas agencies too
    item_attributes = {"brand": "Cafpi", "brand_wikidata": "Q2932922", "name": "Cafpi"}
    sitemap_urls = ["https://www.cafpi.fr/waytoparadise.xml"]
    sitemap_rules = [(r"/agences/[^/]+$", "parse_sd")]
    wanted_types = ["FinancialService"]
    search_for_twitter = False

    def post_process_item(self, item, response, ld_data, **kwargs):
        item["ref"] = response.url.split("/")[-1]
        item["branch"] = item.pop("name").removeprefix("CAFPI - ")
        if m := re.search(r"latitude = (-?[\d.]+),\s+longitude = (-?[\d.]+);", response.text):
            item["lat"], item["lon"] = m.groups()
        if "/build/" in item["image"]:
            item["image"] = None
        if item.get("facebook") == "https://fr-fr.facebook.com/cafpi":
            item["facebook"] = None
        apply_category(Categories.OFFICE_FINANCIAL, item)
        yield item
