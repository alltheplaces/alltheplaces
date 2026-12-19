from typing import Any, Iterable

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import DAYS_DE, OpeningHours
from locations.items import Feature


class IntersportCHSpider(Spider):
    name = "intersport_ch"
    item_attributes = {"brand": "Intersport", "brand_wikidata": "Q666888"}
    start_urls = ["https://www.intersport.ch/pages/store-locator"]

    def parse(self, response: Response, **kwargs: Any) -> Iterable[Feature]:
        for location in response.xpath('//li[@class="store-list-item"]'):
            item = Feature()
            item["website"] = response.urljoin(location.xpath(".//h2/a/@href").get())
            item["ref"] = item["website"].rsplit("/", 1)[1]
            item["branch"] = location.xpath("normalize-space(.//h2/a)").get().removeprefix("INTERSPORT ")
            item["addr_full"] = location.xpath('normalize-space(.//p[@class="store-address"])').get()
            item["postcode"] = location.xpath("@data-postal_code").get()
            item["city"] = location.xpath("@data-city").get()
            item["lat"] = location.xpath("@data-lat").get()
            item["lon"] = location.xpath("@data-lng").get()
            item["phone"] = location.xpath('.//a[starts-with(@href, "tel:")]/@href').get()

            item["opening_hours"] = OpeningHours()
            for row in location.xpath('.//div[@class="store-opening-hours"]//tr'):
                day = DAYS_DE[row.xpath("normalize-space(./td[1])").get()]
                times = row.xpath("normalize-space(./td[2])").get()
                if times == "Geschlossen":
                    item["opening_hours"].set_closed(day)
                    continue
                for shift in times.split(","):
                    open_time, close_time = shift.split("-")
                    item["opening_hours"].add_range(day, open_time.strip(), close_time.strip())

            apply_category(Categories.SHOP_SPORTS, item)
            yield item
