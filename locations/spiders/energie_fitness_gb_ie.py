from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider
from locations.pipelines.address_clean_up import merge_address_lines


class EnergieFitnessGBIESpider(JSONBlobSpider):
    name = "energie_fitness_gb_ie"
    item_attributes = {"brand": "énergie Fitness", "brand_wikidata": "Q109855553"}
    start_urls = ["https://www.energiefitness.com/api/locations"]
    locations_key = "data"

    def pre_process_data(self, feature: dict) -> None:
        feature.update(feature["customProperties"]["locationDetails"]["contactDetails"])

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        item["branch"] = item.pop("name").removeprefix("Energie Fitness ")
        item["street_address"] = merge_address_lines([feature["streetAddressLine1"], feature["streetAddressLine2"]])
        item["website"] = response.urljoin(feature["urlPath"])
        apply_category(Categories.GYM, item)
        yield item
