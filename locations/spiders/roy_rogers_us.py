import json
import re
from typing import Any, Iterable

from scrapy.http import Response
from scrapy.spiders import Spider

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours
from locations.items import Feature


class RoyRogersUSSpider(Spider):
    name = "roy_rogers_us"
    item_attributes = {"brand": "Roy Rogers", "brand_wikidata": "Q7373311"}
    start_urls = ["https://www.royrogersrestaurants.com/locations"]

    def parse(self, response: Response, **kwargs: Any) -> Iterable[Response]:
        data = json.loads(
            re.search(r'data-drupal-selector="drupal-settings-json"[^>]*>(.*?)</script>', response.text, re.S).group(1)
        )
        for leaflet in data["leaflet"].values():
            for feature in leaflet["features"]:
                yield response.follow(
                    re.search(r'href="([^"]+)"', feature["popup"]).group(1),
                    callback=self.parse_store,
                    meta={"feature": feature},
                )

    def parse_store(self, response: Response, **kwargs: Any) -> Iterable[Feature]:
        feature = response.meta["feature"]
        item = Feature()
        item["ref"] = feature["entity_id"]
        item["branch"] = re.search(r"<h2>(?:<a[^>]*>)?([^<]+)", feature["popup"]).group(1).strip()
        item["lat"] = feature["lat"]
        item["lon"] = feature["lon"]
        item["street_address"] = response.css("p.address .address-line1::text").get()
        item["city"] = response.css("p.address .locality::text").get()
        item["state"] = response.css("p.address .administrative-area::text").get()
        item["postcode"] = response.css("p.address .postal-code::text").get()
        item["phone"] = response.css("p.phone a::text").get()
        item["website"] = response.url
        item["opening_hours"] = OpeningHours()
        hours = " ".join(
            response.xpath('//h3[text()="Hours"]/following-sibling::p[contains(., "AM")][1]//text()').getall()
        )
        item["opening_hours"].add_ranges_from_string(hours.replace("Open Every Day", "Daily"))
        apply_category(Categories.FAST_FOOD, item)
        yield item
