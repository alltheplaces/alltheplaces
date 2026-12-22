import re
from typing import Iterable

from scrapy import Spider
from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import DAYS, OpeningHours
from locations.items import Feature


class CouplandsNZSpider(Spider):
    name = "couplands_nz"
    item_attributes = {"brand": "Coupland's", "brand_wikidata": "Q107297544"}
    allowed_domains = ["www.couplands.co.nz"]
    start_urls = ["https://www.couplands.co.nz/find-a-bakery/"]

    def parse(self, response: TextResponse, **kwargs) -> Iterable[Feature]:
        for store in response.css("article.excerpt-location"):
            item = Feature()
            item["branch"] = store.css("h6::text").get()
            item["ref"] = item["branch"]
            lines = store.css("div.content > p > small.sans::text").getall()
            item["street_address"] = lines[0]
            item["city"] = lines[1]
            item["phone"] = store.css('a[href^="tel:"]::attr(href)').get()
            lat, lon = re.search(
                r"!3d(-?[\d.]+)!4d(-?[\d.]+)", store.css('a[href*="maps/place"]::attr(href)').get()
            ).groups()
            item["lat"], item["lon"] = float(lat), float(lon)

            hours = OpeningHours()
            open_time, close_time = re.findall(
                r"\d+(?:\.\d+)?[ap]m", "".join(store.css("div.hours *::text").getall()).lower().replace(" ", "")
            )
            hours.add_days_range(DAYS, open_time, close_time, time_format=["%I%p", "%I.%M%p"])
            item["opening_hours"] = hours

            apply_category(Categories.SHOP_BAKERY, item)
            yield item
