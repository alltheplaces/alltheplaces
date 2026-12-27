import locale
import re
from typing import Any, AsyncIterator

import scrapy
from scrapy.http import JsonRequest, Response

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.country_utils import CountryUtils
from locations.dict_parser import DictParser
from locations.hours import DAYS, OpeningHours

# The Nissan API returns `address.state` as a 4-character code for Japanese
# dealers, where the first two digits are the JIS prefecture code, e.g. "06a3"
# for a dealer in Yamagata Prefecture. Map those codes to the Japanese
# prefecture names expected in `addr:province` (not `addr:state`).
PREFECTURES = {
    "01": "北海道",
    "02": "青森県",
    "03": "岩手県",
    "04": "宮城県",
    "05": "秋田県",
    "06": "山形県",
    "07": "福島県",
    "08": "茨城県",
    "09": "栃木県",
    "10": "群馬県",
    "11": "埼玉県",
    "12": "千葉県",
    "13": "東京都",
    "14": "神奈川県",
    "15": "新潟県",
    "16": "富山県",
    "17": "石川県",
    "18": "福井県",
    "19": "山梨県",
    "20": "長野県",
    "21": "岐阜県",
    "22": "静岡県",
    "23": "愛知県",
    "24": "三重県",
    "25": "滋賀県",
    "26": "京都府",
    "27": "大阪府",
    "28": "兵庫県",
    "29": "奈良県",
    "30": "和歌山県",
    "31": "鳥取県",
    "32": "島根県",
    "33": "岡山県",
    "34": "広島県",
    "35": "山口県",
    "36": "徳島県",
    "37": "香川県",
    "38": "愛媛県",
    "39": "高知県",
    "40": "福岡県",
    "41": "佐賀県",
    "42": "長崎県",
    "43": "熊本県",
    "44": "大分県",
    "45": "宮崎県",
    "46": "鹿児島県",
    "47": "沖縄県",
}


class NissanSpider(scrapy.Spider):
    name = "nissan"
    BRANDS = {
        "nissan": {"brand": "Nissan", "brand_wikidata": "Q20165"},
        "infiniti": {"brand": "Infiniti", "brand_wikidata": "Q29714"},
    }
    # Each country has its own set of service IDs, it's a bit tedious to map them all,
    # so just mapping the known ones for now.
    CAR_SALES_IDS = ["de_nissan_NCD", "us_en_nissan_S_SLS"]
    CAR_SERVICE_IDS = ["de_nissan_AR", "de_nissan_KL", "us_en_nissan_S_CLSN", "us_en_nissan_S_ES", "us_en_nissan_S_SVC"]
    USED_CAR_SALES_IDS = ["de_nissan_UV", "us_en_nissan_S_CPO"]

    def __init__(self) -> None:
        self._countries = CountryUtils().gc.get_countries_by_names()

    async def start(self) -> AsyncIterator[JsonRequest]:
        for brand in self.BRANDS:
            for loc in locale.locale_alias.keys():
                if not re.fullmatch("[a-z]{2}_[a-z]{2}", loc):
                    continue
                loc = loc[:3] + loc[3:].upper()
                yield JsonRequest(
                    url=f"https://eu.nissan-api.net/v2/publicAccessToken?locale={loc}&scope=READ&proxy=*&brand={brand}&environment=prod",
                    headers={"origin": "https://www.nissan-global.com"},
                    callback=self.parse_token,
                    cb_kwargs={"brand": brand},
                )

    def parse_token(self, response: Response, brand: str) -> Any:
        token = response.json()["access_token"]
        yield JsonRequest(
            url="https://eu.nissan-api.net/v2/dealers?size=-1&include=openingHours",
            headers={"accesstoken": f"Bearer {token}"},
            callback=self.parse_dealers,
            cb_kwargs={"brand": brand},
            dont_filter=True,
        )

    def parse_dealers(self, response: Response, brand: str) -> Any:
        for dealer in response.json()["dealers"]:
            dealer["id"] = dealer.pop("dealerId")
            item = DictParser.parse(dealer)
            state = item["state"]
            if state in self._countries:
                item["country"] = item.pop("state")
            elif (
                isinstance(state, str)
                and state[:2] in PREFECTURES
                and re.fullmatch(r"[0-9]{2}[0-9a-z]{2}", state.lower())
            ):
                # Japanese dealer addresses use a 4-character state code whose
                # first two digits are the JIS prefecture code, e.g. "06a3".
                # Japanese prefectures are tagged as addr:province, not addr:state.
                item["extras"]["addr:province"] = PREFECTURES[state[:2]]
                item.pop("state")
            for w in dealer["contact"].get("websites", []):
                item["website"] = w.get("url")
                break

            oh = OpeningHours()
            for day in dealer.get("openingHours", {}).get("regularOpeningHours", []):
                for interval in day.get("openIntervals", []):
                    oh.add_range(
                        # weekDay is 1 to 7, 1 being Monday
                        day=DAYS[day["weekDay"] - 1],
                        open_time=self._clean_time(interval["openFrom"]),
                        close_time=self._clean_time(interval["openUntil"]),
                        time_format="%H:%M",
                    )
            item["opening_hours"] = oh
            item.update(self.BRANDS[brand])

            services = [s["id"] for s in dealer.get("services", [])]

            if self.is_car_sales(services):
                sales_item = item.deepcopy()
                sales_item["ref"] = f"{item['ref']}-sales"
                apply_category(Categories.SHOP_CAR, sales_item)
                apply_yes_no(Extras.VEHICLE_USED_CAR_SALES, sales_item, self.is_used_car_sales(services))
                yield sales_item

            if self.is_car_service(services):
                service_item = item.deepcopy()
                service_item["ref"] = f"{item['ref']}-service"
                apply_category(Categories.SHOP_CAR_REPAIR, service_item)
                yield service_item

            if not (self.is_car_sales(services) or self.is_car_service(services)):
                # Fallback for locations that don't have mapping at the moment
                apply_category(Categories.SHOP_CAR, item)
                yield item

    def is_car_sales(self, services: list[str]) -> bool:
        return any(s in services for s in self.CAR_SALES_IDS + self.USED_CAR_SALES_IDS)

    def is_car_service(self, services: list[str]) -> bool:
        return any(s in services for s in self.CAR_SERVICE_IDS)

    def is_used_car_sales(self, services: list[str]) -> bool:
        return any(s in services for s in self.USED_CAR_SALES_IDS)

    @staticmethod
    def _clean_time(time: str) -> str:
        # Some times are "." separated, e.g. "08.00"
        # Some times are missing the minutes, e.g. "12"
        # Some times have seconds, e.g. "08:00:00"

        time = time.strip()
        hours, minutes, *_ = re.split("[:.]", time + ":00")
        return hours + ":" + minutes
