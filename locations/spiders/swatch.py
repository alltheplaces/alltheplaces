import re

import scrapy

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.hours import OpeningHours, sanitise_day
from locations.pipelines.address_clean_up import merge_address_lines

COUNTRIES = [
    "AD",
    "AE",
    "AL",
    "AM",
    "AR",
    "AT",
    "AU",
    "AZ",
    "BE",
    "BG",
    "BH",
    "BM",
    "BY",
    "CA",
    "CH",
    "CI",
    "CL",
    "CN",
    "CO",
    "CR",
    "CY",
    "CZ",
    "DE",
    "DK",
    "EC",
    "EG",
    "ES",
    "FR",
    "GB",
    "GE",
    "GH",
    "GP",
    "GR",
    "GT",
    "HK",
    "HR",
    "ID",
    "IE",
    "IN",
    "IQ",
    "IR",
    "IT",
    "JO",
    "JP",
    "KR",
    "KW",
    "KY",
    "LI",
    "LU",
    "MA",
    "ME",
    "MK",
    "MN",
    "MO",
    "MQ",
    "MT",
    "MU",
    "MV",
    "MX",
    "MY",
    "NG",
    "NL",
    "NO",
    "OM",
    "PA",
    "PF",
    "PH",
    "PL",
    "PR",
    "PT",
    "PY",
    "QA",
    "RE",
    "RO",
    "RS",
    "RU",
    "SA",
    "SE",
    "SG",
    "SI",
    "SK",
    "SV",
    "TH",
    "TN",
    "TR",
    "TW",
    "UA",
    "US",
    "UY",
    "UZ",
    "VE",
    "VN",
    "ZA",
]


class SwatchSpider(scrapy.Spider):
    name = "swatch"
    item_attributes = {"brand": "Swatch", "brand_wikidata": "Q573422"}
    allowed_domains = ["www.swatch.com"]
    custom_settings = {"ROBOTSTXT_OBEY": False}

    async def start(self):
        for country in COUNTRIES:
            yield scrapy.Request(
                url=f"https://www.swatch.com/on/demandware.store/Sites-swarp-AM-Site/en_US/Stores-FindStores?dwfrm_findStores_countryCode={country}&dwfrm_findStores_officialStores=true",
                callback=self.parse,
            )

    def parse(self, response):
        for store in response.json()["stores"]:
            item = DictParser.parse(store)
            item["ref"] = store["ID"]
            item["branch"] = item.pop("name")
            item["street_address"] = merge_address_lines([store["address1"], store["address2"]])
            if item.get("email") == "connect@swatch.us":
                item["email"] = None
            oh = OpeningHours()
            for entry in store["preRenderedStoreHours"]:
                day = sanitise_day(entry["day"])
                ranges = re.findall(r"(\d{1,2}:\d{2})\s*-\s*(\d{1,2}:\d{2})", entry["hours"])
                if ranges:
                    for open_time, close_time in ranges:
                        oh.add_range(day, open_time, close_time)
                else:
                    oh.set_closed(day)
            item["opening_hours"] = oh
            apply_category(Categories.SHOP_WATCHES, item)
            yield item
