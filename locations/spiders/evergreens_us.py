from typing import Any, Iterable

from scrapy.http import Response
from scrapy.spiders import Spider

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours
from locations.items import Feature


class EvergreensUSSpider(Spider):
    name = "evergreens_us"
    item_attributes = {"brand": "Evergreens", "brand_wikidata": "Q109328830"}
    start_urls = ["https://evergreens.com/locations/"]

    def parse(self, response: Response, **kwargs: Any) -> Iterable[Feature]:
        for location in response.css("div.marker"):
            item = Feature()
            item["ref"] = location.attrib["data-id"]
            item["branch"] = location.attrib["data-title"]
            item["addr_full"] = location.attrib["data-address"]
            item["lat"] = location.attrib["data-latitude"]
            item["lon"] = location.attrib["data-longitude"]
            item["phone"] = location.attrib["data-phone-number"]
            item["website"] = location.attrib["data-link"]
            item["opening_hours"] = OpeningHours()
            item["opening_hours"].add_ranges_from_string(location.attrib["data-hours"].replace("///", " "))
            apply_category(Categories.FAST_FOOD, item)
            item["extras"]["cuisine"] = "salad"
            yield item
