from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.structured_data_spider import StructuredDataSpider
from locations.user_agents import BROWSER_DEFAULT


class TurbotaxUSSpider(SitemapSpider, StructuredDataSpider):
    name = "turbotax_us"
    item_attributes = {"brand": "TurboTax", "brand_wikidata": "Q14477864"}
    sitemap_urls = ["https://turbotax.intuit.com/local-tax-offices-sitemap.xml"]
    sitemap_rules = [(r"/local-tax-offices/\w\w/[\w-]+/(\w+)/$", "parse")]
    wanted_types = ["FinancialService"]
    # The site omits coordinates from the page for the default bot user agent
    custom_settings = {"USER_AGENT": BROWSER_DEFAULT}
    search_for_image = False
    search_for_twitter = False
    search_for_facebook = False

    def post_process_item(self, item, response, ld_data, **kwargs):
        item["ref"] = response.url.split("/")[-2]
        item.pop("image", None)
        item["branch"] = item.pop("name").removeprefix("TurboTax ")
        apply_category(Categories.OFFICE_TAX_ADVISOR, item)
        yield item
