from scrapy.http import Response
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class KParKFRSpider(SitemapSpider, StructuredDataSpider):
    name = "k_par_k_fr"
    item_attributes = {"brand": "K par K", "brand_wikidata": "Q3191596"}
    drop_attributes = {"image"}
    allowed_domains = ["www.kpark.fr"]
    sitemap_urls = ["https://www.kpark.fr/sitemap.xml"]
    sitemap_rules = [(r"/magasins/[^/]+/kpark-[^/]+$", "parse_sd")]
    wanted_types = ["HomeAndConstructionBusiness"]
    search_for_facebook = False
    search_for_twitter = False

    def post_process_item(self, item: Feature, response: Response, ld_data: dict, **kwargs):
        item["branch"] = item.pop("name").removeprefix("KparK ")
        apply_category(Categories.CRAFT_WINDOW_CONSTRUCTION, item)
        yield item
