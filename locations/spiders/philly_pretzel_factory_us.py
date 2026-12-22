from typing import Any, Iterable

from scrapy import Spider
from scrapy.http import Response, XmlResponse

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.hours import OpeningHours
from locations.items import Feature


class PhillyPretzelFactoryUSSpider(Spider):
    name = "philly_pretzel_factory_us"
    item_attributes = {"brand": "Philly Pretzel Factory", "brand_wikidata": "Q60097339"}
    start_urls = [
        "https://phillypretzelfactory.com/wp-content/themes/philly-pretzel-factory/ajax/storelocator.php?lat=39.95&lng=-75.16&radius=10000&onlineOrder=false"
    ]

    def parse(self, response: Response, **kwargs: Any) -> Iterable[Feature]:
        response = response.replace(cls=XmlResponse)
        for marker in response.xpath("//marker"):
            location = marker.attrib
            if "COMING SOON" in location["name"].upper() or "PERMANENTLY CLOSED" in location["name"].upper():
                continue
            item = DictParser.parse(location)
            item["branch"] = item.pop("name")
            item["ref"] = location["id"]
            item["website"] = response.urljoin(f"/locations/{location['slug']}/")
            if hours := location.get("AllHours"):
                item["opening_hours"] = self.parse_hours(hours)
            apply_category(Categories.FAST_FOOD, item)
            yield item

    @staticmethod
    def parse_hours(hours: str) -> OpeningHours:
        oh = OpeningHours()
        for rule in hours.split("<br />"):
            if not rule.strip():
                continue
            day, _, times = rule.partition(": ")
            if times.strip().upper() == "CLOSED":
                oh.set_closed(day)
            else:
                oh.add_ranges_from_string(f"{day} {times}")
        return oh
