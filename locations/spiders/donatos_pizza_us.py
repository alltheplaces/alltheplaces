from typing import Any, Iterable

from scrapy import Request, Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours, sanitise_day
from locations.items import Feature
from locations.pipelines.address_clean_up import merge_address_lines


class DonatosPizzaUSSpider(Spider):
    name = "donatos_pizza_us"
    item_attributes = {"brand": "Donatos Pizza", "brand_wikidata": "Q1240741"}
    allowed_domains = ["client-api.donatos.com"]
    custom_settings = {
        "DEFAULT_REQUEST_HEADERS": {
            "apikey": "ADVRaRHT7gxDR7EqrjDRB5A0mjS13YnaezlQAiQ1Jf4qGrLG",
            "devicetype": "web",
        }
    }
    start_urls = ["https://client-api.donatos.com/alllocations"]

    def parse(self, response: Response, **kwargs: Any) -> Iterable[Request]:
        for location in response.json().values():
            if isinstance(location, dict):
                yield Request(
                    url=f"https://client-api.donatos.com/location?locationId={location['id']}",
                    callback=self.parse_store,
                )

    def parse_store(self, response: Response, **kwargs: Any) -> Iterable[Feature]:
        store = response.json()[0]
        item = Feature()
        item["ref"] = store["id"]
        item["branch"] = store["name"]
        item["street_address"] = merge_address_lines([store["address1"], store["address2"]])
        item["city"] = store["city"]
        item["state"] = store["state"]
        item["postcode"] = store["zip"]
        item["phone"] = store["phone"]
        item["lat"] = store["latitude"]
        item["lon"] = store["longitude"]
        if float(item["lon"]) > 0:
            item["lon"] = -float(item["lon"])
        item["website"] = f"https://www.donatos.com/location/{store['slug']}"

        oh = OpeningHours()
        for rule in store["hours"][:7]:
            day = sanitise_day(rule["day"])
            if rule["isOpen"] == "true":
                close = "24:00" if rule["close"] == "00:00" and rule["open"] != "00:00" else rule["close"]
                oh.add_range(day, rule["open"], close, time_format="%H:%M")
            else:
                oh.set_closed(day)
        item["opening_hours"] = oh

        apply_category(Categories.RESTAURANT, item)
        item["extras"]["cuisine"] = "pizza"
        yield item
