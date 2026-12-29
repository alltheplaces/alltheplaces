import html
import json

from scrapy import Spider
from scrapy.http import FormRequest

from locations.categories import Categories, apply_category, apply_yes_no
from locations.dict_parser import DictParser
from locations.hours import DAYS, OpeningHours


class BoschEbikeSpider(Spider):
    name = "bosch_ebike"
    start_urls = ["https://www.bosch-ebike.com/fr/service/recherche-de-revendeurs"]

    # The locator identifies countries by internal TYPO3 uid, not ISO code
    COUNTRY_ISO = {
        "13": "AT",
        "14": "AU",
        "20": "BE",
        "22": "BG",
        "29": "BR",
        "36": "CA",
        "41": "CH",
        "44": "CL",
        "47": "CO",
        "52": "CY",
        "53": "CZ",
        "54": "DE",
        "56": "DK",
        "61": "EE",
        "65": "ES",
        "67": "FI",
        "72": "FR",
        "74": "GB",
        "79": "GI",
        "85": "GR",
        "93": "HR",
        "95": "HU",
        "97": "IE",
        "98": "IL",
        "103": "IS",
        "104": "IT",
        "107": "JP",
        "115": "KR",
        "122": "LI",
        "126": "LT",
        "127": "LU",
        "128": "LV",
        "144": "MT",
        "148": "MX",
        "157": "NL",
        "158": "NO",
        "162": "NZ",
        "170": "PL",
        "174": "PT",
        "178": "RE",
        "179": "RO",
        "186": "SE",
        "189": "SI",
        "191": "SK",
        "215": "TW",
        "220": "US",
        "225": "VE",
        "235": "ZA",
        "240": "AX",
        "244": "JE",
        "245": "GG",
        "246": "IM",
    }

    def parse(self, response):
        config = json.loads(html.unescape(response.css("dealer-search::attr(data-vue)").get()))
        for uid, country in config["countrySettings"].items():
            south, west, north, east = country["bounds"]
            yield FormRequest(
                config["searchLink"],
                formdata={
                    "tx_vierwdbosch_poi[country]": uid,
                    "tx_vierwdbosch_poi[bounds]": f"{south},{west},{north},{east}",
                },
                headers={"X-Requested-With": "XMLHttpRequest"},
                callback=self.parse_search,
                cb_kwargs={"dealer_link": config["dealerLink"]},
            )

    def parse_search(self, response, dealer_link):
        for poi in json.loads(response.text)["pointsOfInterest"]:
            yield FormRequest(
                dealer_link,
                formdata={"tx_vierwdbosch_poi[dealer]": str(poi["uid"])},
                headers={"X-Requested-With": "XMLHttpRequest"},
                callback=self.parse_dealer,
            )

    def parse_dealer(self, response):
        dealer = json.loads(response.text)
        item = DictParser.parse(dealer)
        item["ref"] = dealer["uid"]
        item["street_address"] = dealer["addressLine1"]
        item["country"] = self.COUNTRY_ISO[str(dealer["country"])]
        if homepage := dealer["homepage"]:
            item["website"] = homepage if "://" in homepage else f"https://{homepage}"
        apply_category(Categories.SHOP_BICYCLE, item)
        if dealer["ebikeExpert"]:
            apply_yes_no("service:bicycle:ebike_maintenance", item, True)
        oh = OpeningHours()
        for day, _closed, opens, closes in dealer["openingHours"]:
            oh.add_range(DAYS[day - 1], opens, closes)
        item["opening_hours"] = oh
        yield item
