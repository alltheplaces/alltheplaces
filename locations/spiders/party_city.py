from typing import Iterable

from locations.items import Feature
from locations.spiders.staples import StaplesSpider
from locations.storefinders.rio_seo import RioSeoSpider


class PartyCitySpider(RioSeoSpider):
    name = "party_city"
    item_attributes = {"name": "Party City", "brand": "Party City", "brand_wikidata": "Q7140896"}
    end_point = "https://maps.partycity.com"

    def post_process_feature(self, feature: Feature, location: dict) -> Iterable[Feature]:
        feature["branch"] = feature.pop("name").removeprefix("Party City at ")
        if feature["branch"].startswith("Staples "):
            feature["branch"] = feature["branch"].removeprefix("Staples ")
            feature["located_in"] = StaplesSpider.item_attributes["brand"]
            feature["located_in_wikidata"] = StaplesSpider.item_attributes["brand_wikidata"]
        if "genericImg" in feature["image"]:
            del feature["image"]
        yield feature
