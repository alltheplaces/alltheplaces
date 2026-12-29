import chompjs
from scrapy import Spider

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.google_url import extract_google_position
from locations.hours import OpeningHours


class MatchboxAUSpider(Spider):
    name = "matchbox_au"
    item_attributes = {"name": "Matchbox", "brand": "Matchbox", "brand_wikidata": "Q117854120"}
    allowed_domains = ["matchbox.com.au"]
    start_urls = ["https://matchbox.com.au/pages/store-locator"]

    def parse(self, response):
        data_json = chompjs.parse_js_object(response.xpath("//script[@data-store-locator-json]/text()").get())
        for location in data_json.values():
            item = DictParser.parse(location)
            item["branch"] = item.pop("name")
            item["website"] = "https://matchbox.com.au" + item["website"]
            if location.get("hours"):
                item["opening_hours"] = OpeningHours()
                item["opening_hours"].add_ranges_from_string(location["hours"].replace("<br />", ""))
            apply_category(Categories.SHOP_HOUSEWARE, item)
            try:
                item["lat"] = float(location["lat"].removeprefix('Number("').removesuffix('")'))
                item["lon"] = float(location["long"].removeprefix('Number("').removesuffix('")'))
            except ValueError:
                item.pop("lat", None)
                item.pop("lon", None)
                yield response.follow(item["website"], self.parse_store, cb_kwargs={"item": item})
            else:
                yield item

    def parse_store(self, response, item):
        extract_google_position(item, response)
        yield item
