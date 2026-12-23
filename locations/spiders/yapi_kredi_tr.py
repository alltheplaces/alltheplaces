from typing import Any, AsyncIterator

from scrapy import Spider
from scrapy.http import JsonRequest, Response

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.dict_parser import DictParser
from locations.hours import DAYS, OpeningHours

API_URL = "https://www.yapikredi.com.tr/api/branch-atm"


class YapiKrediTRSpider(Spider):
    name = "yapi_kredi_tr"
    item_attributes = {"brand": "Yapı Kredi", "brand_wikidata": "Q8049138"}

    async def start(self) -> AsyncIterator[Any]:
        yield JsonRequest(url=f"{API_URL}/search?count=2000", callback=self.parse_branches)
        yield JsonRequest(url=f"{API_URL}/provinces", callback=self.parse_provinces)

    def parse_branches(self, response: Response, **kwargs: Any) -> Any:
        for location in response.json():
            item = DictParser.parse(location)
            item["ref"] = location["code"]
            item["branch"] = item.pop("name").removesuffix(" ŞUBESİ")
            apply_category(Categories.BANK, item)
            yield item

    def parse_provinces(self, response: Response, **kwargs: Any) -> Any:
        for province in response.json():
            yield JsonRequest(
                url=f'{API_URL}/atm-search?cityCode={int(province["key"])}&page=1',
                callback=self.parse_atms,
                cb_kwargs={"city": province["value"]},
            )

    def parse_atms(self, response: Response, city: str) -> Any:
        data = response.json()
        for location in data["items"]:
            item = DictParser.parse(location)
            item.pop("name")
            item["city"] = city
            if location["startHour"] and location["endHour"]:
                item["opening_hours"] = OpeningHours()
                item["opening_hours"].add_days_range(DAYS, location["startHour"], location["endHour"])
            apply_yes_no(Extras.CASH_IN, item, location["canDeposit"])
            apply_yes_no(Extras.CASH_OUT, item, bool(location["withdrawalCurrencies"]))
            apply_yes_no(Extras.WHEELCHAIR, item, location["isDisabledCompatible"])
            apply_category(Categories.ATM, item)
            yield item

        if data["page"] == 1:
            for page in range(2, data["totalPages"] + 1):
                yield response.follow(
                    response.url.replace("page=1", f"page={page}"), self.parse_atms, cb_kwargs={"city": city}
                )
