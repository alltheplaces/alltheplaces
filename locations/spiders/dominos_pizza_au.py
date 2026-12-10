import re
from typing import Any

from scrapy.http import Response
from scrapy.spiders import SitemapSpider

from locations.hours import DAYS_FULL, OpeningHours
from locations.items import Feature
from locations.user_agents import BROWSER_DEFAULT


class DominosPizzaAUSpider(SitemapSpider):
    name = "dominos_pizza_au"
    item_attributes = {"brand": "Domino's", "brand_wikidata": "Q839466"}
    sitemap_urls = ["https://www.dominos.com.au/sitemap.aspx"]
    sitemap_rules = [(r"/store/[a-z]+-[a-z0-9-]+-\d+/?$", "parse")]
    custom_settings = {"DOWNLOAD_TIMEOUT": 180, "USER_AGENT": BROWSER_DEFAULT}

    def parse(self, response: Response, **kwargs: Any) -> Any:
        item = Feature()
        item["ref"] = re.search(r"-(\d+)/?$", response.url).group(1)
        item["website"] = response.url
        item["lat"] = response.xpath('//input[@id="store-lat"]/@value').get()
        item["lon"] = response.xpath('//input[@id="store-lon"]/@value').get()
        item["branch"] = response.xpath('//div[@class="storetitle"]/text()').get("").removeprefix("Domino's").strip()
        if item["branch"].upper().startswith("ZZZ"):
            return  # Test store
        item["phone"] = response.xpath('//div[@id="store-tel"]/a/@href').get("").removeprefix("tel:")

        address = [
            line.strip(" ,\r\n\t")
            for line in response.xpath('//a[@id="open-map-address"]/text()').getall()
            if line.strip(" ,\r\n\t")
        ]
        if address and (m := re.fullmatch(r"(.+?)\s+([A-Z]{2,3})\s+(\d{4})", address[-1])):
            item["city"], item["state"], item["postcode"] = m.groups()
            item["street_address"] = ", ".join(address[:-1])

        # A closure banner means the listed week is not the normal trading pattern.
        if not response.xpath('//div[@class="store-closure"]'):
            item["opening_hours"] = oh = OpeningHours()
            for day in response.xpath('//span[contains(@class, "trading-time")]'):
                day_name = day.xpath('normalize-space(.//span[@class="trading-day"])').get()
                hours = day.xpath('normalize-space(.//span[@class="trading-hour"])').get()
                if day_name not in DAYS_FULL:
                    continue
                if hours.upper() == "CLOSED":
                    oh.set_closed(day_name)
                elif " - " in hours:
                    oh.add_range(day_name, *hours.split(" - "), time_format="%I:%M %p")

        yield item
