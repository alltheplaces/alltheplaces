from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.structured_data_spider import StructuredDataSpider


class GroupamaFRSpider(SitemapSpider, StructuredDataSpider):
    name = "groupama_fr"
    item_attributes = {"brand": "Groupama", "brand_wikidata": "Q3083531"}
    allowed_domains = ["agences.groupama.fr"]
    sitemap_urls = ["https://agences.groupama.fr/robots.txt"]
    # Skips head offices and back-office sites ("siege-social-", "centre-de-gestion-"...).
    sitemap_rules = [(r"/assurances/agence-", "parse_sd")]
    wanted_types = ["InsuranceAgency"]
    search_for_facebook = False
    search_for_twitter = False

    def post_process_item(self, item, response, ld_data, **kwargs):
        item["ref"] = item["ref"].rsplit("#store-", 1)[-1]
        item["branch"] = item.pop("name").removeprefix("Agence Groupama")
        apply_category(Categories.OFFICE_INSURANCE, item)
        yield item
