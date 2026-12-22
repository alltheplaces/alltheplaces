from typing import Any, Iterable

from scrapy.http import Response
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.items import Feature, set_temporarily_closed
from locations.structured_data_spider import StructuredDataSpider


class TacoBuenoSpider(SitemapSpider, StructuredDataSpider):
    name = "taco_bueno"
    item_attributes = {"name": "Taco Bueno", "brand": "Taco Bueno", "brand_wikidata": "Q7673958"}
    sitemap_urls = ["https://locations.tacobueno.com/sitemap.xml"]
    sitemap_rules = [(r"^https://locations\.tacobueno\.com/[^/]+/[^/]+/$", "parse_sd")]
    wanted_types = ["Restaurant"]
    drop_attributes = {"image", "twitter"}

    def post_process_item(self, item: Feature, response: Response, ld_data: dict, **kwargs: Any) -> Iterable[Feature]:
        item["ref"] = response.xpath("//title/text()").re_first(r"Taco Bueno - (\d+)")
        item["branch"] = item.pop("name")
        amenities = {amenity["name"] for amenity in ld_data["amenityFeature"]}
        apply_yes_no(Extras.INDOOR_SEATING, item, "Dine In" in amenities)
        apply_yes_no(Extras.DRIVE_THROUGH, item, "Drive Thru" in amenities)
        if response.xpath('//p[@id="openClosedLabel"]/text()').get() == "Temporarily Closed":
            set_temporarily_closed(item)
        apply_category(Categories.FAST_FOOD, item)
        yield item
