from typing import Any, AsyncIterator, Iterable

from scrapy.http import FormRequest, JsonRequest, Response
from scrapy.spiders import Spider

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.hours import DAYS, DAYS_FULL, OpeningHours
from locations.items import Feature


class GarageSpider(Spider):
    name = "garage"
    item_attributes = {"brand": "Garage", "brand_wikidata": "Q5521860"}
    organization_id = "f_ecom_bksx_prd"
    site_id = "DynamiteGarageUS"

    async def start(self) -> AsyncIterator[FormRequest]:
        yield FormRequest(
            url=f"https://www.garageclothing.com/mobify/slas/private/shopper/auth/v1/organizations/{self.organization_id}/oauth2/token",
            formdata={"grant_type": "client_credentials", "channel_id": self.site_id},
        )

    def parse(self, response: Response, **kwargs: Any) -> Any:
        yield JsonRequest(
            url=f"https://www.garageclothing.com/mobify/proxy/api/store/shopper-stores/v1/organizations/{self.organization_id}/store-search?distanceUnit=km&latitude=45&longitude=-100&maxDistance=20012&siteId={self.site_id}&offset=0&limit=200",
            headers={"Authorization": f"Bearer {response.json()['access_token']}"},
            callback=self.parse_locations,
            cb_kwargs={"offset": 0},
        )

    def parse_locations(self, response: Response, offset: int) -> Iterable[Feature | JsonRequest]:
        token = response.request.headers["Authorization"]
        locations = response.json()["data"]
        for location in locations:
            if location["c_brand"] != "Garage":
                continue
            item = DictParser.parse(location)
            item["branch"] = item.pop("name").removeprefix("Garage ")
            if not item["branch"] or item["branch"].startswith("G "):
                continue  # Internal warehouse and recall locations, not stores
            oh = OpeningHours()
            for day, day_name in zip(DAYS, DAYS_FULL):
                day_name = day_name.lower()
                if not location.get(f"c_{day_name}Open"):
                    continue
                if location[f"c_{day_name}Open"] == "CLOSED":
                    oh.set_closed(day)
                else:
                    oh.add_range(
                        day,
                        location[f"c_{day_name}Open"],
                        location[f"c_{day_name}Close"],
                        time_format="%H:%M",
                    )
            item["opening_hours"] = oh
            apply_category(Categories.SHOP_CLOTHES, item)
            yield item
        if locations:
            yield JsonRequest(
                url=response.url.replace(f"offset={offset}", f"offset={offset + 200}"),
                headers={"Authorization": token},
                callback=self.parse_locations,
                cb_kwargs={"offset": offset + 200},
            )
