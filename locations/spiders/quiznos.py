import scrapy

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.hours import DAYS_FULL, OpeningHours
from locations.items import Feature
from locations.pipelines.address_clean_up import merge_address_lines


class QuiznosSpider(scrapy.Spider):
    name = "quiznos"
    item_attributes = {"brand": "Quiznos", "brand_wikidata": "Q1936229"}
    allowed_domains = ["restaurants.quiznos.com"]
    start_urls = [
        "https://restaurants.quiznos.com/api/stores-by-bounds?bounds={%22south%22:-90,%22west%22:-180,%22north%22:90,%22east%22:180}"
    ]

    def parse(self, response):
        for store in response.json():
            hours = OpeningHours()

            for day in map(str.lower, DAYS_FULL):
                start_time = store["hour_open_" + day]
                end_time = store["hour_close_" + day]
                if start_time == end_time == "Closed":
                    hours.set_closed(day)
                    continue
                elif start_time == end_time == "Open 24 Hours":
                    start_time = end_time = "12:00 AM"
                hours.add_range(day, start_time, end_time, ["%I:%M %p", "%I%p"])

            properties = {
                "lat": store["latitude"],
                "lon": store["longitude"],
                "ref": store["number"],
                "website": store["order_url"],
                "phone": store["phone_number"],
                "branch": store["name"],
                "opening_hours": hours,
                "street_address": merge_address_lines([store["address_line_1"], store["address_line_2"]]),
                "city": store["city"],
                "state": store["province"],
                "postcode": store["postal_code"],
                "country": store["country"],
            }

            apply_category(Categories.FAST_FOOD, properties)
            apply_yes_no(Extras.TAKEAWAY, properties, store["has_to_go"], False)
            apply_yes_no(Extras.DELIVERY, properties, store["has_deliveries"] == 1, False)

            yield Feature(**properties)
