from typing import Iterable

from scrapy import Selector
from scrapy.http import Response
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class BasicFitSpider(SitemapSpider, StructuredDataSpider):
    name = "basic_fit"
    item_attributes = {"brand": "Basic-Fit", "brand_wikidata": "Q40165577"}
    allowed_domains = ["www.basic-fit.com"]
    sitemap_urls = [
        f"https://www.basic-fit.com/sitemap-store-en-{country}-custom-sitemap.xml"
        for country in ["be", "de", "es", "fr", "lu", "nl"]
    ]
    sitemap_rules = [(r"/clubs/", "parse_sd")]
    wanted_types = ["ExerciseGym"]
    drop_attributes = {"facebook", "twitter"}

    def post_process_item(self, item: Feature, response: Response, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item["ref"] = response.url.removesuffix(".html").rsplit("-", 1)[1]
        item["branch"] = item.pop("name").removeprefix("Gym ")
        apply_category(Categories.GYM, item)
        yield item

    def extract_amenity_features(self, item: Feature, selector: Selector, ld_item: dict) -> None:
        features = [feature["name"] for feature in ld_item.get("amenityFeature", [])]
        apply_yes_no(Extras.WHEELCHAIR, item, "Wheelchair accessible" in features)
