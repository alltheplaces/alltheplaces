from typing import Iterable

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import DAYS_CZ, OpeningHours, day_range, sanitise_day
from locations.items import Feature


class RossmannCZSpider(Spider):
    name = "rossmann_cz"
    item_attributes = {"brand": "Rossmann", "brand_wikidata": "Q316004"}
    start_urls = ["https://www.rossmann.cz/prodejny"]

    def parse(self, response: Response) -> Iterable[Feature]:
        for store in response.xpath('//a[contains(concat(" ", normalize-space(@class), " "), " store ")]'):
            item = Feature()
            item["ref"] = store.xpath("./@href").get()
            item["website"] = response.urljoin(item["ref"])
            item["lat"] = store.xpath("./@data-latitude").get()
            item["lon"] = store.xpath("./@data-longitude").get()
            item["addr_full"] = store.xpath('.//span[@class="store__address"]/text()').get()

            oh = OpeningHours()
            for row in store.xpath('.//div[@class="store-hours"]/div[strong]'):
                parts = row.xpath("normalize-space(strong)").get().removesuffix(":").split("–")
                days = day_range(
                    sanitise_day(parts[0], DAYS_CZ),
                    sanitise_day(parts[-1], DAYS_CZ),
                )
                hours = row.xpath("normalize-space(span)").get()
                if hours == "Zavřeno":
                    oh.set_closed(days)
                else:
                    open_time, close_time = (time.strip() for time in hours.split("–"))
                    oh.add_days_range(days, open_time, close_time)
            item["opening_hours"] = oh

            apply_category(Categories.SHOP_CHEMIST, item)
            yield item
