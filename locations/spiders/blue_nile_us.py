import json
from typing import Iterable

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.hours import DAYS, DAYS_FULL, OpeningHours
from locations.items import Feature
from locations.user_agents import BROWSER_DEFAULT


class BlueNileUSSpider(Spider):
    name = "blue_nile_us"
    custom_settings = {"USER_AGENT": BROWSER_DEFAULT, "CONCURRENT_REQUESTS": 4}
    item_attributes = {"brand": "Blue Nile", "brand_wikidata": "Q4929570"}
    start_urls = ["https://www.bluenile.com/jewelry-stores"]

    def parse(self, response: Response) -> Iterable[Feature]:
        for url in response.xpath("//a/@href").re(r"/jewelry-stores/(?:store-[a-z-]+|georgetown-showroom|new-york)"):
            yield response.follow(url, callback=self.parse_store)

    def parse_store(self, response: Response) -> Iterable[Feature]:
        data = json.loads(response.xpath('//script[@data-app-selector="ssrData"]/text()').get())["ssrPageData"]
        store = data["cmsData"]["parsedCustomProps"]["store"]
        item = DictParser.parse(store)
        item["ref"] = store["storeID"]
        item["branch"] = item.pop("name")
        item["street_address"] = item.pop("street")
        item["website"] = response.url

        oh = OpeningHours()
        for day in data.get("openHours", []):
            day_name = DAYS[DAYS_FULL.index(day["dayOfWeek"])]
            if day["isOpen"]:
                oh.add_range(
                    day_name, day["operationalHours"]["begins"], day["operationalHours"]["ends"], time_format="%I:%M %p"
                )
            else:
                oh.set_closed(day_name)
        item["opening_hours"] = oh

        apply_category(Categories.SHOP_JEWELRY, item)
        yield item
