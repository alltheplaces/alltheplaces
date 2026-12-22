from typing import Any, AsyncIterator

from scrapy import Spider
from scrapy.http import JsonRequest, Response

from locations.categories import Categories, apply_category
from locations.hours import DAYS_FROM_SUNDAY, OpeningHours
from locations.items import Feature


class DuchessUSSpider(Spider):
    name = "duchess_us"
    item_attributes = {"brand": "Duchess", "brand_wikidata": "Q111698565"}
    allowed_domains = ["www.myduchess.com"]

    async def start(self) -> AsyncIterator[JsonRequest]:
        yield JsonRequest(
            url="https://www.myduchess.com/wp-json/wp/v2/stores?per_page=100&page=1",
            meta={"page": 1},
        )

    def parse(self, response: Response, **kwargs: Any) -> Any:
        stores = response.json()
        for store in stores:
            address = store["acf"]["address"]
            item = Feature()
            item["ref"] = store["title"]["rendered"]
            item["branch"] = store["acf"]["location_name"].strip().removesuffix("Duchess").strip()
            item["lat"] = address["lat"]
            item["lon"] = address["lng"]
            item["street_address"] = f"{address['street_number']} {address['street_name']}"
            item["city"] = address["city"]
            item["state"] = address["state_short"]
            item["postcode"] = address["post_code"]
            item["phone"] = store["acf"]["phone"]
            item["extras"]["ref:google:place_id"] = address["place_id"]

            hours = store["acf"]["hours"]
            if hours["open_247"]:
                item["opening_hours"] = "24/7"
            else:
                oh = OpeningHours()
                for day, key in zip(
                    DAYS_FROM_SUNDAY,
                    ["sunday", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday"],
                ):
                    if start := hours[f"{key}_start"]:
                        # The site's own locator renders a start with no end as open until midnight
                        oh.add_range(day, start, hours[f"{key}_end"] or "12:00 am", time_format="%I:%M %p")
                item["opening_hours"] = oh

            apply_category(Categories.SHOP_CONVENIENCE, item)
            yield item

        if len(stores) == 100:
            page = response.meta["page"] + 1
            yield JsonRequest(
                url=f"https://www.myduchess.com/wp-json/wp/v2/stores?per_page=100&page={page}",
                meta={"page": page},
            )
