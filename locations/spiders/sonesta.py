import json
import re
from typing import Iterable

from scrapy import Selector
from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider

BRANDS = {
    "Americas Best Value Inn": "Q4742512",
    "Red Lion Hotels": "Q25047720",
    "Red Lion Inn & Suites": "Q25047720",
    "Sonesta": "Q81003878",
    "Sonesta ES Suites": "Q81007929",
    "Sonesta Select": "Q109272530",
    "Sonesta Simply Suites": "Q109272879",
}


class SonestaSpider(SitemapSpider, StructuredDataSpider):
    name = "sonesta"
    sitemap_urls = ["https://www.sonesta.com/sitemap.xml"]
    sitemap_rules = [(r"^https://www\.sonesta\.com/hotels/[^/]+$", "parse")]
    wanted_types = ["Hotel"]
    search_for_email = False
    search_for_facebook = False

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        brand = re.search(r'\\"brand\\":\\"(.+?)\\"', response.text).group(1)
        item["brand"] = json.loads(f'"{brand}"')
        item["brand_wikidata"] = BRANDS.get(item["brand"])

        apply_category(Categories.HOTEL, item)
        yield item

    def extract_amenity_features(self, item: Feature | dict, selector: Selector, ld_item: dict) -> None:
        for feature in ld_item.get("amenityFeature", []):
            match feature["name"]:
                case "Wireless Internet" | "Free Wi-Fi":
                    apply_yes_no(Extras.WIFI, item, feature["value"])
                case "Pet Friendly" | "Pet-Friendly":
                    apply_yes_no(Extras.PETS_ALLOWED, item, feature["value"])
                case "Swimming Pool" | "Outdoor Pool" | "Indoor Pool":
                    apply_yes_no(Extras.SWIMMING_POOL, item, feature["value"])
                case "Parking" | "Free Parking" | "Valet Parking" | "Truck & Bus Parking":
                    apply_yes_no(Extras.PARKING, item, feature["value"])
                case "Bar":
                    apply_yes_no(Extras.BAR, item, feature["value"])
