from typing import Any, Iterable

from scrapy import Spider
from scrapy.http import Request, Response

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours, sanitise_day
from locations.items import Feature
from locations.user_agents import BROWSER_DEFAULT


class BarrosPizzaUSSpider(Spider):
    name = "barros_pizza_us"
    item_attributes = {"brand": "Barro's Pizza", "brand_wikidata": "Q29583246"}
    allowed_domains = ["barrospizza.com"]
    start_urls = ["https://barrospizza.com/wp-json/wp/v2/locations?per_page=100"]
    custom_settings = {"USER_AGENT": BROWSER_DEFAULT}

    def parse(self, response: Response, **kwargs: Any) -> Iterable[Request]:
        for location in response.json():
            yield Request(location["link"], callback=self.parse_store)

    def parse_store(self, response: Response, **kwargs: Any) -> Iterable[Feature]:
        item = Feature()
        button = response.css("button.btn--save-location")
        item["ref"] = button.attrib["data-post-id"]
        item["lat"] = button.attrib["data-lat"]
        item["lon"] = button.attrib["data-lng"]
        item["branch"] = response.css(".store-location-card__title::text").get().strip()
        item["addr_full"] = response.css(".store-location-card__address a::text").get().strip()
        item["phone"] = response.css(".store-location-card__phone a::text").get()
        item["website"] = response.url

        oh = OpeningHours()
        for row in response.css(".hours-row"):
            day, times = row.css("span::text").getall()
            open_time, close_time = times.split("–")
            oh.add_range(sanitise_day(day), open_time.strip(), close_time.strip(), time_format=["%I:%M%p", "%I%p"])
        item["opening_hours"] = oh

        apply_category(Categories.RESTAURANT, item)
        item["extras"]["cuisine"] = "pizza"
        yield item
