from typing import Iterable

from scrapy.http import Response
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class SushiShopCASpider(SitemapSpider, StructuredDataSpider):
    name = "sushi_shop_ca"
    item_attributes = {"brand": "Sushi Shop", "brand_wikidata": "Q64840990"}
    sitemap_urls = ["https://locations.sushishop.com/robots.txt"]
    sitemap_rules = [
        (
            r"^https://locations\.sushishop\.com/(ab|bc|mb|nb|nl|ns|nt|nu|on|pe|qc|sk|yt)/[^/]+/[^/]+$",
            "parse_sd",
        )
    ]
    wanted_types = ["Restaurant"]
    time_format = "%I:%M%p"
    drop_attributes = {"image"}

    def pre_process_data(self, ld_data: dict, **kwargs):
        for rule in ld_data.get("openingHoursSpecification", []):
            if rule["opens"] == "Closed" or rule["closes"] == "Closed":
                rule["opens"] = rule["closes"] = None  # Closed, not 24 hours

    def post_process_item(self, item: Feature, response: Response, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item.pop("name", None)
        item["branch"] = response.xpath("//h1/text()").get().removeprefix("Sushi Shop").strip()
        apply_category(Categories.FAST_FOOD, item)
        yield item
