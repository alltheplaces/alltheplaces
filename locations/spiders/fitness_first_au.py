import scrapy

from locations.categories import Extras, apply_yes_no
from locations.dict_parser import DictParser
from locations.pipelines.address_clean_up import merge_address_lines


class FitnessFirstAUSpider(scrapy.Spider):
    name = "fitness_first_au"
    item_attributes = {"brand": "Fitness First", "brand_wikidata": "Q127120"}
    start_urls = ["https://api.fitnessfirst.com.au/clubs/v1/allclubs"]

    def parse(self, response, **kwargs):
        for gym in response.json()["clubs"]:
            gym.update(gym.pop("address"))
            item = DictParser.parse(gym)
            item["branch"] = item.pop("name")
            apply_yes_no(Extras.WHEELCHAIR, item, "Disabled Access" in gym["facilities"])
            apply_yes_no(Extras.PARKING, item, "Free Parking" in gym["facilities"])
            apply_yes_no(Extras.WIFI, item, "Free Wifi" in gym["facilities"])
            item["street_address"] = merge_address_lines([gym.get("street1"), gym.get("street2")])
            item["website"] = f'https://www.fitnessfirst.com.au{gym["slug"]}'
            if gym["is24Hours"]:
                item["opening_hours"] = "24/7"

            yield item
