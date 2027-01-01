from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class NineRoundSpider(SitemapSpider, StructuredDataSpider):
    name = "nine_round"
    item_attributes = {"name": "9Round", "brand": "9Round", "brand_wikidata": "Q120122534"}
    sitemap_urls = ["https://www.9round.com/robots.txt", "https://www.9round.ca/robots.txt"]
    sitemap_rules = [(r"/locations/[a-z]{2}/[^/]+/[^/]+$", "parse_sd")]
    wanted_types = ["ExerciseGym"]
    drop_attributes = {"image"}
    name_is_branch = True

    def post_process_item(self, item: Feature, response, ld_data: dict, **kwargs):
        # The source has stray U+202A (left-to-right embedding) characters
        item["branch"] = item["branch"].split("-", 1)[-1].replace("\u202a", "").strip()
        item["street_address"] = item["street_address"].replace("\u202a", "")
        if item.get("facebook") == "https://www.facebook.com/9RoundOfficial":
            del item["facebook"]
        apply_category(Categories.GYM, item)
        yield item
