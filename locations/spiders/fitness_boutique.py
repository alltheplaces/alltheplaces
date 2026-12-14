import json
import re
import unicodedata

import scrapy
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.hours import DAYS_FR, OpeningHours, sanitise_day
from locations.items import Feature
from locations.pipelines.address_clean_up import merge_address_lines


class FitnessBoutiqueSpider(scrapy.Spider):
    name = "fitness_boutique"
    item_attributes = {"brand": "FitnessBoutique", "brand_wikidata": "Q65151892"}
    start_urls = ["https://www.fitnessboutique.fr/pages/trouver-magasin"]

    def parse(self, response: Response):
        stores = json.loads(response.xpath("//script[@data-stores-json]/text()").get())["locations"]
        for store in stores:
            address = store.pop("address")
            store.update(store.pop("details"))
            store["ref"] = store.pop("code")
            store["street_address"] = merge_address_lines([address.pop("address1"), address.pop("address2")])
            store.update(address)
            item = DictParser.parse(store)
            item["branch"] = item.pop("name").removeprefix("FitnessBoutique ")
            apply_category(Categories.SHOP_SPORTS, item)
            slug = re.sub(
                r"[^a-z0-9]+",
                "-",
                unicodedata.normalize("NFKD", store["name"].lower()).encode("ascii", "ignore").decode(),
            ).strip("-")
            item["website"] = f"https://www.fitnessboutique.fr/pages/{slug}"
            yield scrapy.Request(item["website"], callback=self.parse_store, cb_kwargs={"item": item})

    def parse_store(self, response: Response, item: Feature):
        oh = OpeningHours()
        for li in response.xpath(
            '//span[contains(concat(" ", normalize-space(@class), " "), " contained-heading ")]/ancestor::li[1]'
        ):
            day = sanitise_day(li.css("span.contained-heading::text").get(), DAYS_FR)
            for hours in li.css("div.rte ::text").getall():
                hours = hours.strip()
                if not hours or hours.lower() == "non stop":
                    continue
                if hours.lower() == "fermé":
                    oh.set_closed(day)
                else:
                    start, end = hours.split("-")
                    oh.add_range(day, start, end)
        item["opening_hours"] = oh
        yield item
