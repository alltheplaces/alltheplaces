import json
import re
from datetime import date

import scrapy

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours
from locations.items import Feature
from locations.pipelines.address_clean_up import merge_address_lines


class JohnstonAndMurphyUSSpider(scrapy.Spider):
    name = "johnston_and_murphy_us"
    item_attributes = {"brand": "Johnston & Murphy", "brand_wikidata": "Q6268615"}
    allowed_domains = ["johnstonmurphy.com"]
    start_urls = ["https://www.johnstonmurphy.com/store-locator"]

    def parse(self, response, **kwargs):
        for state in response.css(
            'select[name="dwfrm_storelocator_stateUSCA"] option[value!=""]::attr(value)'
        ).getall():
            yield response.follow(
                f"/store-locator-us?dwfrm_storelocator_stateUSCA={state}", callback=self.parse_store_list
            )

    def parse_store_list(self, response, **kwargs):
        coords = {}
        if blob := response.css("[data-locations]::attr(data-locations)").get():
            for entry in json.loads(blob):
                store_id = re.search(r'data-store-id="(\d+)"', entry["infoWindowHtml"]).group(1)
                coords[store_id] = (entry["latitude"], entry["longitude"])

        # The hours are for the current week with no dates, so from Thanksgiving to New Year they aren't the regular ones.
        holiday_season = not (1, 7) < (date.today().month, date.today().day) < (11, 19)

        for card in response.css("div.card-body.retailstores, div.card-body.factorystores"):
            item = Feature()
            item["ref"] = card.css("::attr(id)").get()
            item["branch"] = card.css(".store-details-row::attr(data-store-name)").get()
            item["street_address"] = merge_address_lines(card.css("address > span::text").getall())
            city, state_postcode = " ".join(" ".join(card.css("address::text").getall()).split()).split(", ")
            item["city"] = city
            item["state"], item["postcode"] = state_postcode.split(" ")
            item["phone"] = card.css("a.storelocator-phone::text").get()
            item["website"] = response.urljoin(card.css("a.store-map::attr(href)").get())
            item["lat"], item["lon"] = coords[item["ref"]]

            hours = card.css(".store-hours-widget::attr(data-weekly-hours)").get()
            if hours and not holiday_season:
                oh = OpeningHours()
                for entry in json.loads(hours):
                    if entry["open"]:
                        oh.add_range(entry["day"], entry["open"], entry["close"], time_format="%H:%M")
                    else:
                        oh.set_closed(entry["day"])
                item["opening_hours"] = oh

            apply_category(Categories.SHOP_SHOES, item)
            yield item
