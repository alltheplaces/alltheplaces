import re
from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature, set_planned, set_temporarily_closed
from locations.structured_data_spider import StructuredDataSpider


class CostcutterGBSpider(SitemapSpider, StructuredDataSpider):
    name = "costcutter_gb"
    item_attributes = {"brand": "Costcutter", "brand_wikidata": "Q5175072"}
    allowed_domains = ["costcutter.co.uk"]
    sitemap_urls = ["https://store-locator.costcutter.co.uk/sitemap.xml"]
    sitemap_rules = [(r"uk/en-gb/[-\w]+/[-\w/]+/(\d+)$", "parse")]
    wanted_types = ["FoodEstablishment"]
    drop_attributes = {"image"}
    search_for_facebook = False
    search_for_twitter = False

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        if img := response.xpath('//source[contains(@srcset, "api.mapbox.com")]/@srcset').get():
            if m := re.search(r"\((-?\d+\.\d+),(-?\d+\.\d+)\)", img):
                item["lon"], item["lat"] = m.groups()

        name, _, status = item["name"].rpartition(" - ")
        if status.lower() in ("now open", "now open!", "store now open"):
            item["name"] = name
        elif status.lower() == "coming soon":
            item["name"] = name
            set_planned(item)
        elif status.lower() == "temp closed":
            item["name"] = name
            set_temporarily_closed(item)

        apply_category(Categories.SHOP_CONVENIENCE, item)

        yield item
