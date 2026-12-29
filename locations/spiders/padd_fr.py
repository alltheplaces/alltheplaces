import html
import json
import re
from typing import Iterable

from scrapy import Request
from scrapy.http import TextResponse

from locations.categories import Categories, Sport, add_sport, apply_category
from locations.hours import DAYS_FR, OpeningHours
from locations.items import Feature
from locations.playwright_spider import PlaywrightSpider
from locations.settings import DEFAULT_PLAYWRIGHT_SETTINGS
from locations.user_agents import BROWSER_DEFAULT


class PaddFRSpider(PlaywrightSpider):
    name = "padd_fr"
    item_attributes = {"brand": "PADD", "name": "PADD"}
    start_urls = ["https://www.padd.fr/nos-magasins"]
    custom_settings = DEFAULT_PLAYWRIGHT_SETTINGS | {"USER_AGENT": BROWSER_DEFAULT}

    def parse(self, response: TextResponse) -> Iterable[Request]:
        for raw in response.xpath("//@data-store").getall():
            store = json.loads(html.unescape(raw))
            yield Request(store["route"], callback=self.parse_store, cb_kwargs={"store": store})

    def parse_store(self, response: TextResponse, store: dict) -> Iterable[Feature]:
        item = Feature()
        item["ref"] = store["id"]
        item["branch"] = store["name"].strip()
        item["street_address"] = store["address"].strip()
        item["city"] = store["city"].strip()
        item["postcode"] = store["postal_code"].strip()
        item["phone"] = store["phone"]
        item["website"] = store["route"]
        if store["latitude"] and store["longitude"]:
            item["lat"] = store["latitude"]
            item["lon"] = store["longitude"]
        if image := response.xpath('//@data-src-medium[contains(., "img/magasin/")][contains(., "medium.jpg")]').get():
            item["image"] = image
        oh = OpeningHours()
        for day_fr, times in store["schedule"].items():
            day = DAYS_FR[day_fr]
            if not times.strip():
                oh.set_closed(day)
                continue
            for m in re.finditer(r"(\d{1,2})h(\d{2})\s*-\s*(\d{1,2})h(\d{2})", times):
                oh.add_range(day, f"{m[1]}:{m[2]}", f"{m[3]}:{m[4]}")
        item["opening_hours"] = oh
        apply_category(Categories.SHOP_SPORTS, item)
        add_sport(Sport.EQUESTRIAN, item)
        yield item
