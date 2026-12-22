from json import loads
from typing import Any

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.dict_parser import DictParser
from locations.hours import DAYS_IT, OpeningHours
from locations.spiders.burger_king import BURGER_KING_SHARED_ATTRIBUTES


class BurgerKingITSpider(Spider):
    name = "burger_king_it"
    item_attributes = BURGER_KING_SHARED_ATTRIBUTES
    start_urls = ["https://burgerking.it/trova-un-ristorante"]
    custom_settings = {"METAREFRESH_ENABLED": False, "ROBOTSTXT_OBEY": False}

    def parse(self, response: Response, **kwargs: Any) -> Any:
        blob = response.xpath('//script[contains(text(), "dati_pagina")]/text()').re_first(r"JSON.parse\('(.+)'\);")
        data = loads(bytes(blob, "utf-8").decode("unicode_escape"))

        for store in data["stores"]:
            if not store["storeId"] or store["name"].startswith(("Store Test ", "Store Laboratorio Kiosk ")):
                continue
            for key in ("latitude", "longitude"):
                value = store[key].replace(",", ".")
                if value.count(".") == 2:
                    value = "".join(value.rsplit(".", 1))
                store[key] = value
            item = DictParser.parse(store)
            item["ref"] = store["storeId"]
            item["branch"] = item.pop("name")
            item["addr_full"] = store["address"]
            item["city"] = store["name"]
            postcode = store["address"].rsplit(",", 1)[-1].strip()
            if len(postcode) in (4, 5) and postcode.isdigit():
                item["postcode"] = postcode.zfill(5)

            apply_category(Categories.FAST_FOOD, item)
            apply_yes_no(Extras.DELIVERY, item, "HomeDelivery" in store["servizi"])
            apply_yes_no(Extras.DRIVE_THROUGH, item, "KingDrive" in store["servizi"])
            apply_yes_no(Extras.PARKING, item, "Parking" in store["servizi"])
            apply_yes_no(Extras.WIFI, item, "WIFI" in store["servizi"])

            item["opening_hours"] = OpeningHours()
            for day_name, hours in (store["orari"] or {}).get("ristorante", {}).items():
                if hours["lunch_end"] and hours["dinner_start"]:
                    item["opening_hours"].add_range(DAYS_IT[day_name.title()], hours["lunch_start"], hours["lunch_end"])
                    item["opening_hours"].add_range(
                        DAYS_IT[day_name.title()], hours["dinner_start"], hours["dinner_end"]
                    )
                else:
                    item["opening_hours"].add_range(
                        DAYS_IT[day_name.title()], hours["lunch_start"], hours["dinner_end"]
                    )

            yield item
