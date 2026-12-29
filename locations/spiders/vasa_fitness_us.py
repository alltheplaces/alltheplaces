import html
from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider
from locations.pipelines.address_clean_up import merge_address_lines


class VasaFitnessUSSpider(JSONBlobSpider):
    name = "vasa_fitness_us"
    item_attributes = {"brand": "VASA Fitness", "brand_wikidata": "Q108816909"}
    start_urls = ["https://vasafitness.com/wp-json/wp/v2/vasa_locations?per_page=100"]
    name_is_branch = True

    def pre_process_data(self, feature: dict) -> None:
        feature.update(feature["acf"]["location_details"][0])
        feature["name"] = html.unescape(feature["title"]["rendered"])
        feature["street_address"] = merge_address_lines([feature["address_line_1"], feature["address_line_2"]])

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        if feature["gym_status"] == "coming-soon":
            return
        item["website"] = feature["link"]
        if item.get("email") == "info@vasafitness.com":
            item["email"] = None
        oh = OpeningHours()
        for day, entries in feature["acf"]["standard_open_times"][0].items():
            for entry in entries:
                if entry["open"]:
                    oh.add_range(day, entry["opening_time"], entry["closing_time"], time_format=["%H:%M:%S", "%H:%M"])
                else:
                    oh.set_closed(day)
        item["opening_hours"] = oh
        apply_category(Categories.GYM, item)
        yield item
