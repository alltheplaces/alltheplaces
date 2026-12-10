import re
from typing import Any, AsyncIterator

from scrapy import Spider
from scrapy.http import FormRequest, Response

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours
from locations.items import Feature
from locations.user_agents import BROWSER_DEFAULT


class ErbertAndGerbertsSpider(Spider):
    name = "erbert_and_gerberts"
    item_attributes = {"brand": "Erbert & Gerbert's", "brand_wikidata": "Q5385097"}
    allowed_domains = ["erbertandgerberts.com"]
    custom_settings = {"USER_AGENT": BROWSER_DEFAULT}

    async def start(self) -> AsyncIterator[FormRequest]:
        yield FormRequest(
            "https://www.erbertandgerberts.com/wp-content/themes/erbertandgerberts/ajax/store-search-loop.php",
            formdata={"lat": "44.5", "lng": "-93.5", "location": "", "radius": "5000"},
        )

    def parse(self, response: Response, **kwargs: Any) -> Any:
        for location in response.xpath('//li[contains(@class, "accordion__item")]'):
            website = location.xpath('.//a[contains(@href, "/locations/")]/@href').get()
            item = Feature()
            item["website"] = website
            item["ref"] = website.rstrip("/").split("/")[-1]
            item["branch"] = location.xpath("normalize-space(.//h3)").get()
            item["lat"] = location.xpath("string(.//@data-lat)").get()
            item["lon"] = location.xpath("string(.//@data-lng)").get()
            address_lines = location.xpath(".//address/text()").getall()
            item["street_address"] = address_lines[0]
            if m := re.match(r"(.+), ([A-Z]{2}) (\d{5})", address_lines[1]):
                item["city"], item["state"], item["postcode"] = m.groups()
            item["phone"] = location.xpath('.//a[starts-with(@href, "tel:")]/text()').get()
            item["extras"]["website:orders"] = location.xpath('.//a[contains(@href, "olo.com")]/@href').get()
            item["opening_hours"] = oh = OpeningHours()
            for row in location.xpath('.//div[@class="store__hours"]//li'):
                oh.add_ranges_from_string(" ".join(row.xpath("normalize-space(.)").get().split()))
            apply_category(Categories.FAST_FOOD, item)
            yield item
