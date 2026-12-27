from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.structured_data_spider import StructuredDataSpider


class FarmersInsuranceUSSpider(SitemapSpider, StructuredDataSpider):
    name = "farmers_insurance_us"
    item_attributes = {"brand": "Farmers Insurance", "brand_wikidata": "Q1396863"}
    allowed_domains = ["agents.farmers.com"]
    sitemap_urls = ["https://agents.farmers.com/sitemap.xml"]
    sitemap_rules = [(r"https://agents\.farmers\.com/\w{2}/[-\w]+/[-\w]+/?$", "parse_sd")]
    wanted_types = ["InsuranceAgency"]
    custom_settings = {"ROBOTSTXT_OBEY": False}

    def post_process_item(self, item, response, ld_data, **kwargs):
        item["ref"] = response.url
        if item["facebook"] == "https://www.facebook.com/FarmersInsurance":
            item["facebook"] = None
        if item["twitter"] == "wearefarmers":
            item["twitter"] = None
        if item["image"].endswith("/farmers.jpg"):
            item["image"] = None
        apply_category(Categories.OFFICE_INSURANCE, item)
        yield item
