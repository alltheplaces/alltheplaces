import chompjs
from scrapy import Spider
from scrapy.http import JsonRequest, TextResponse

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.hours import OpeningHours


class BerkotsSuperFoodsUSSpider(Spider):
    name = "berkots_super_foods_us"
    item_attributes = {"brand": "Berkot's Super Foods", "brand_wikidata": "Q118594324"}
    start_urls = ["https://berkotfoods.com/store-finder/"]

    def parse(self, response: TextResponse):
        api_key = chompjs.parse_js_object(response.xpath('//script[contains(text(), "hs_api_key")]/text()').get())[
            "hs_api_key"
        ]
        yield JsonRequest(
            url="https://user-api.gethomesome.com/locations",
            headers={"apikey": api_key},
            callback=self.parse_locations,
        )

    def parse_locations(self, response: TextResponse):
        for location in response.json():
            if location["isDisabled"]:
                continue
            item = DictParser.parse(location)
            item["ref"] = location["uniqueName"]
            item["branch"] = item.pop("name")
            oh = OpeningHours()
            for day_time in location["operatingHours"]:
                open_time, close_time = day_time["hours"].split("-")
                oh.add_range(
                    day=day_time["day"], open_time=open_time.strip(), close_time=close_time.strip(), time_format="%I%p"
                )
            item["opening_hours"] = oh
            apply_category(Categories.SHOP_SUPERMARKET, item)
            yield item
