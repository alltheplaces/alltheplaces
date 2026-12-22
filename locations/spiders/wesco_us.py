import re
from typing import Any

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.items import Feature


class WescoUSSpider(Spider):
    name = "wesco_us"
    item_attributes = {"brand": "Wesco", "brand_wikidata": "Q7949045"}
    allowed_domains = ["gowesco.com", "google.com"]
    start_urls = ["https://www.gowesco.com/locations.html"]

    def parse(self, response: Response, **kwargs: Any) -> Any:
        mid = response.xpath('//iframe[contains(@src, "google.com/maps/d/")]/@src').re_first(r"[?&]mid=([\w-]+)")
        yield response.follow(f"https://www.google.com/maps/d/kml?mid={mid}&forcekml=1", callback=self.parse_kml)

    def parse_kml(self, response: Response, **kwargs: Any) -> Any:
        response.selector.remove_namespaces()
        for placemark in response.xpath("//Placemark"):
            name = re.sub(r"\s+", " ", placemark.xpath("name/text()").get() or "").strip()
            if not (match := re.match(r"Wesco (\d+)", name)):
                continue
            item = Feature()
            item["ref"] = match.group(1)
            item["name"] = name
            if description := placemark.xpath("description/text()").get():
                item["addr_full"] = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", description)).strip()
            item["lon"], item["lat"] = placemark.xpath("Point/coordinates/text()").get().strip().split(",")[:2]
            apply_category(Categories.SHOP_CONVENIENCE, item)
            yield item
