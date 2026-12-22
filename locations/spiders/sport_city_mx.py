from typing import Any, AsyncIterator, Iterable

from scrapy import Spider
from scrapy.http import FormRequest, Response

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.hours import DAYS_ES, DELIMITERS_ES, OpeningHours
from locations.items import Feature


class SportCityMXSpider(Spider):
    name = "sport_city_mx"
    item_attributes = {"name": "Sport City", "brand": "Sport City", "brand_wikidata": "Q115251285"}

    def make_request(self, page: int) -> FormRequest:
        return FormRequest(
            url="https://sportcity.com.mx/clubes",
            formdata={"category": "all", "page": str(page)},
            headers={"X-OCTOBER-REQUEST-HANDLER": "onFilterItem", "X-Requested-With": "XMLHttpRequest"},
            cb_kwargs={"page": page},
        )

    async def start(self) -> AsyncIterator[FormRequest]:
        yield self.make_request(1)

    def parse(self, response: Response, page: int, **kwargs: Any) -> Iterable[Feature | FormRequest]:
        data = response.json()["data"]
        for club in data["items"]:
            # Promotions are listed alongside the clubs, without a city category
            if not club["categories"]:
                continue
            fields = club["dynamic_fields"]
            item = Feature()
            item["ref"] = club["id"]
            item["branch"] = club["name"]
            item["lat"] = fields["latitud"]
            item["lon"] = fields["longitud"]
            # Address and phone are prefixed with a label, e.g. "Dirección Club Carso: "
            item["addr_full"] = fields["direccion"].split(":", 1)[-1]
            item["phone"] = fields["telefono"].split(":", 1)[-1]
            item["website"] = club["url"]
            item["image"] = (club.get("featured_image") or {}).get("url")

            facilities = [facility["caption"].strip() for facility in fields["instalaciones"] or []]
            apply_yes_no(Extras.SWIMMING_POOL, item, "Alberca" in facilities)
            apply_yes_no("sauna", item, "Sauna" in facilities)
            apply_yes_no(Extras.KIDS_AREA, item, fields["kids"] == "1")

            item["opening_hours"] = OpeningHours()
            item["opening_hours"].add_ranges_from_string(fields["horario"], days=DAYS_ES, delimiters=DELIMITERS_ES)

            apply_category(Categories.GYM, item)
            yield item

        if page < data["pagination"]["last_page"]:
            yield self.make_request(page + 1)
