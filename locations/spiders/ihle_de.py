import re
from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import Spider

from locations.categories import Categories, apply_category
from locations.hours import DAYS_DE, DELIMITERS_DE, OpeningHours
from locations.items import Feature

MARKER_RE = re.compile(
    r'LatLng\("([0-9.\-]+)","([0-9.\-]+)"\).*?'
    r'<div class="infobox"><div class="h5[^>]*>([^<]+)</div><span[^>]*>(.*?)</span></div>',
    re.S,
)


class IhleDESpider(Spider):
    name = "ihle_de"
    item_attributes = {"brand": "Ihle", "brand_wikidata": "Q1626371"}
    start_urls = ["https://www.ihle.de/standorte"]

    def parse(self, response: TextResponse, **kwargs) -> Iterable[Feature]:
        for lat, lon, store_name, body in MARKER_RE.findall(response.text):
            if store_name == "Landbäckerei Ihle GmbH":
                continue
            item = Feature()
            item["lat"] = lat
            item["lon"] = lon
            parts = [part.strip() for part in body.split("<br>")]
            item["street_address"] = parts[0]
            item["postcode"], item["city"] = parts[1].split(" ", 1)
            item["phone"] = parts[2]
            item["ref"] = store_name + item["phone"]
            if store_name.startswith("BAKER"):
                item["name"] = "BAKER’S"
                item["branch"] = store_name.removeprefix("BAKER’S ")
            else:
                item["branch"] = store_name.removeprefix("IHLE ")
            hours = re.split(r"(?:Restaurant|Gastronomie|Bakers)\b", parts[3])[0]
            item["opening_hours"] = OpeningHours()
            item["opening_hours"].add_ranges_from_string(hours, days=DAYS_DE, delimiters=DELIMITERS_DE)
            apply_category(Categories.SHOP_BAKERY, item)
            yield item
