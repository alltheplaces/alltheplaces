import json
from typing import Any, Iterable

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import DAYS, OpeningHours
from locations.items import Feature
from locations.pipelines.address_clean_up import merge_address_lines


class SunsetGrillCASpider(Spider):
    name = "sunset_grill_ca"
    item_attributes = {"brand": "Sunset Grill", "brand_wikidata": "Q62112489"}
    start_urls = ["https://locations.sunsetgrill.ca/"]

    def parse(self, response: Response, **kwargs: Any) -> Iterable[Feature]:
        page_data = json.loads(response.xpath('//script[@id="__NEXT_DATA__"]/text()').get())
        for location in page_data["props"]["pageProps"]["locations"]:
            item = Feature()
            item["ref"] = location["store_code"]
            item["street_address"] = merge_address_lines([location["address_line_1"], location["address_line_2"]])
            item["city"] = location["city"]
            item["state"] = location["region"]
            item["postcode"] = location["postal_code"]
            item["lat"] = location["latitude"]
            item["lon"] = location["longitude"]
            item["phone"] = location["phones"][0]["number"]
            item["website"] = location["website"]

            oh = OpeningHours()
            for day in location["hours"]:
                if day["is_closed"]:
                    oh.set_closed(DAYS[day["day_of_week"] - 1])
                for interval in day["intervals"]:
                    oh.add_range(DAYS[day["day_of_week"] - 1], interval["open_time"], interval["close_time"])
            item["opening_hours"] = oh

            apply_category(Categories.RESTAURANT, item)
            item["extras"]["cuisine"] = "american"

            yield item
