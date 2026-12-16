from typing import Any, Iterable

from scrapy.http import Response
from scrapy.spiders import Spider

from locations.categories import Categories, apply_category
from locations.items import Feature


class NormandinCASpider(Spider):
    name = "normandin_ca"
    item_attributes = {"brand": "Normandin", "brand_wikidata": "Q3343885"}
    allowed_domains = ["restaurantnormandin.com"]
    start_urls = ["https://restaurantnormandin.com/wp-json/wp/v2/places?per_page=100"]

    def parse(self, response: Response, **kwargs: Any) -> Iterable[Feature]:
        for place in response.json():
            item = Feature()
            item["ref"] = str(place["id"])
            item["branch"] = place["title"]["rendered"].removeprefix("Normandin ")
            item["website"] = place["link"]
            acf = place["acf"]
            item["lat"] = acf["osm_coordinates"]["lat"]
            item["lon"] = acf["osm_coordinates"]["lng"]
            item["phone"] = acf["telephone"]
            item["postcode"] = acf["code_postal"]
            address = (acf["address"] or acf["osm_coordinates"]["address"].removesuffix(", Canada Québec")).strip()
            parts = []
            for chunk in address.split(", "):
                parts.extend(chunk.split(". "))
            province = None
            while parts[-1] in ("Québec", "QC"):
                province = parts.pop()
            if not item["postcode"]:
                tokens = parts[-1].split(" ")
                item["postcode"] = " ".join(tokens[:2])
                parts[-1] = " ".join(tokens[2:])
            if parts[0].isdigit():
                item["street_address"] = " ".join(parts[:2])
                parts = parts[2:]
            else:
                item["street_address"] = parts[0]
                parts = parts[1:]
            item["city"] = parts[-1] if parts else province
            item["state"] = "QC"
            apply_category(Categories.RESTAURANT, item)
            yield item
