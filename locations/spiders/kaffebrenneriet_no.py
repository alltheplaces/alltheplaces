import json
import re
from typing import Iterable

from scrapy import Spider
from scrapy.http import Request, TextResponse

from locations.categories import Categories, apply_category
from locations.hours import DAYS, OpeningHours
from locations.items import Feature


class KaffebrennerietNOSpider(Spider):
    name = "kaffebrenneriet_no"
    item_attributes = {"brand": "Kaffebrenneriet", "brand_wikidata": "Q6346093"}
    start_urls = ["https://www.kaffebrenneriet.no/finn-butikk"]

    def parse(self, response: TextResponse) -> Iterable[Request]:
        locations = json.loads(re.search(r"var \$locations = (\[.*?\]);", response.text, re.S).group(1))
        for location in locations:
            item = Feature()
            item["ref"] = location["id"]
            item["lat"] = location["latitude"]
            item["lon"] = location["longitude"]
            street, _, branch = location["title"].replace(" – ", " - ").partition(" - ")
            item["street_address"] = street
            item["branch"] = branch.strip()
            item["website"] = response.urljoin(location["url"])

            oh = OpeningHours()
            for days, hours in [
                (DAYS[:5], location["openingHours"]),
                (["Sa"], location["openingSaturday"]),
                (["Su"], location["openingSunday"]),
            ]:
                if hours == "Stengt":
                    for day in days:
                        oh.set_closed(day)
                elif "/" not in hours:
                    oh.add_days_range(days, hours.split("-")[0], hours.split("-")[1])
            item["opening_hours"] = oh

            yield response.follow(location["url"], callback=self.parse_store, cb_kwargs={"item": item})

    def parse_store(self, response: TextResponse, item: Feature) -> Iterable[Feature]:
        text = re.sub(r"\s+", " ", response.xpath("string(//body)").get())
        address = text.split("Her finner du oss:")[1].split("Telefon:")[0].strip().rstrip(",")
        street, _, postcode_city = address.rpartition(",")
        item["street_address"] = street.strip()
        item["postcode"] = postcode_city.strip().split(" ")[0]
        item["city"] = postcode_city.strip().split(" ", 1)[1]
        item["phone"] = text.split("Telefon:")[1].split("Åpningstider:")[0].strip()
        apply_category(Categories.CAFE, item)
        yield item
