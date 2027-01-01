from typing import AsyncIterator, Iterable

from scrapy import Spider
from scrapy.http import JsonRequest, Response

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.dict_parser import DictParser
from locations.hours import DAYS, DAYS_EN, OpeningHours
from locations.items import Feature
from locations.user_agents import BROWSER_DEFAULT


class WatsonsSpider(Spider):
    name = "watsons"
    item_attributes = {"brand": "Watsons", "brand_wikidata": "Q7974785"}
    custom_settings = {
        "DOWNLOAD_HANDLERS": {"https": "scrapy.core.downloader.handlers.http2.H2DownloadHandler"},
        "USER_AGENT": BROWSER_DEFAULT,
    }

    async def start(self) -> AsyncIterator[JsonRequest]:
        yield JsonRequest(
            "https://api.watsons.com.tr/api/v2/wtctr/stores?lang=tr_TR&radius=10000&pageSize=100000&fields=FULL"
        )
        for domain, code, language in [
            ("com.my", "my", "en"),
            ("co.id", "id", "id"),
            ("com.sg", "sg", "en"),
            ("co.th", "th", "th"),
            ("com.ph", "ph", "en"),
            ("com.hk", "hk", "zh_HK"),
            ("com.tw", "tw", "zh_TW"),
            ("vn", "vn", "vi"),
        ]:
            yield JsonRequest(
                f"https://api.watsons.{domain}/api/v2/wtc{code}/stores/watStores?currentPage=0&pageSize=100000&isCceOrCc=false&fields=FULL&lang={language}"
            )

    def parse(self, response: Response, **kwargs) -> Iterable[Feature]:
        for location in response.json()["stores"]:
            address = location.pop("address")
            address.pop("region", None)
            location.update(address)
            location["id"] = location["name"]
            location["name"] = location.pop("displayName")
            item = DictParser.parse(location)
            item["branch"] = item.pop("name")
            item["street_address"] = address["line1"]
            item["street"] = item["housenumber"] = None
            # "0" and "." are the source's placeholders for an empty line2
            item["addr_full"] = item["addr_full"].replace(", 0, ", ", ").replace(", ., ", ", ")
            # Central hotline rather than a store number
            if item["phone"] and item["phone"].endswith("79199999"):
                item["phone"] = None
            # Drop out of range source coordinates
            if abs(float(item.get("lat") or 0)) > 90 or abs(float(item.get("lon") or 0)) > 180:
                item["lat"] = item["lon"] = None
            if item["country"] in ("HK", "MO"):
                item["brand"] = item["name"] = "屈臣氏 Watsons"
            if item["country"] == "MY":
                item["state"], item["city"] = item["city"], None
            elif item["country"] == "SG":
                item["state"] = item["city"] = None
            elif item["country"] in ("HK", "TH"):
                item["city"] = None
            elif item["country"] in ("TR", "TW"):
                item["state"] = None
            elif "~" in item["city"]:
                item["state"], item["city"] = item["city"].split("~")
            if item["country"] == "PH":
                item["state"] = item["state"].replace("_", " ")
                item["city"] = item["city"].replace("_", " ")
            if item["city"] == item["state"]:
                item["city"] = None
            item["website"] = response.urljoin(location["url"].split("?")[0]).replace("//api.", "//www.")
            if images := location.get("storeImages"):
                item["image"] = response.urljoin(images[0]["url"])
            features = {feature["code"] for feature in location.get("elabFeatures", [])}
            apply_yes_no(Extras.DELIVERY, item, bool(features & {"94", "95"}))
            apply_yes_no(Extras.DOG, item, "F" in features)
            item["opening_hours"] = self.parse_hours(location["openingHours"])
            apply_category(Categories.SHOP_CHEMIST, item)
            yield item

    @staticmethod
    def parse_hours(opening_hours: dict) -> OpeningHours:
        oh = OpeningHours()
        for rule in opening_hours.get("weekDayOpeningList") or []:
            day = DAYS[(rule["weekDayNum"] - 1) % 7] if "weekDayNum" in rule else DAYS_EN[rule["shortenedWeekDay"]]
            if rule["closed"]:
                oh.set_closed(day)
                continue
            opening, closing = rule["openingTime"], rule["closingTime"]
            if opening == closing:
                continue
            oh.add_range(
                day,
                f"{opening['hour']:02}:{opening['minute']:02}",
                f"{closing['hour']:02}:{closing['minute']:02}",
            )
        return oh
