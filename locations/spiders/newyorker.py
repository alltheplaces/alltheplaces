import scrapy

from locations.dict_parser import DictParser
from locations.hours import OpeningHours, sanitise_day
from locations.pipelines.address_clean_up import merge_address_lines


class NewyorkerSpider(scrapy.Spider):
    name = "newyorker"
    start_urls = ["https://api.newyorker.de/csp/stores/store/query?limit=10000"]

    item_attributes = {"brand": "New Yorker", "brand_wikidata": "Q706421"}

    def parse(self, response, **kwargs):
        for store in response.json().get("items"):
            oh = OpeningHours()
            for day in store["opening_times"]:
                oh.add_range(
                    day=sanitise_day(day.get("week_day")), open_time=day.get("opening"), close_time=day.get("closing")
                )
            address_data = store["address"]
            item = DictParser.parse(store)
            item["name"], _, item["branch"] = address_data["headline"].partition(" | ")
            item["addr_full"] = merge_address_lines(
                filter(
                    None,
                    [address_data["address_line_1"], address_data["address_line_2"], address_data["address_line_3"]],
                )
            )
            item["phone"] = address_data["phone"]
            item["opening_hours"] = oh
            yield item
