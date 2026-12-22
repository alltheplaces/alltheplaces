from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.structured_data_spider import StructuredDataSpider


class CousinsSubsUSSpider(SitemapSpider, StructuredDataSpider):
    name = "cousins_subs_us"
    item_attributes = {"brand": "Cousins Subs", "brand_wikidata": "Q5178843"}
    sitemap_urls = ["https://www.cousinssubs.com/sitemap.xml"]
    sitemap_rules = [(r"https://www.cousinssubs.com/locations-directory/[^/]+/[^/]+/[^/]+$", "parse")]

    wanted_types = ["Restaurant"]
    name_is_branch = True
    search_for_twitter = False
    search_for_facebook = False
    search_for_image = False

    def post_process_item(self, item, response, ld_data, **kwargs):
        item["ref"] = response.url
        item["branch"] = item["branch"].removesuffix(" - NOW OPEN & NEWLY REMODELED!")
        apply_category(Categories.FAST_FOOD, item)
        yield item
