import json
from typing import Any

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import DAYS_GR, DELIMITERS_EN, OpeningHours
from locations.items import Feature
from locations.settings import DEFAULT_PLAYWRIGHT_SETTINGS
from locations.user_agents import BROWSER_DEFAULT


class SklavenitisGRSpider(Spider):
    name = "sklavenitis_gr"
    item_attributes = {"brand": "Σκλαβενίτης", "brand_wikidata": "Q7536037"}
    start_urls = ["https://www.sklavenitis.gr/about/katastimata/"]
    # TODO: Technically, doesn't need to be playwright as I can get it to work via url when copying what my browser does
    is_playwright_spider = True
    custom_settings = DEFAULT_PLAYWRIGHT_SETTINGS | {"USER_AGENT": BROWSER_DEFAULT}

    def parse(self, response: Response, **kwargs: Any) -> Any:
        for card in response.xpath('//*[@class="storeCard"]'):
            marker = json.loads(card.xpath("@data-map-marker").get())
            item = Feature()
            item["ref"] = marker["ID"]
            item["lat"] = marker["Latitude"]
            item["lon"] = marker["Longitude"]
            item["addr_full"] = card.xpath('normalize-space(.//*[@class="storeCard__address"]/text()[last()])').get()
            item["phone"] = card.xpath('.//*[@class="storeCard__phones"]/a/@href').get("").replace("tel:", "")
            item["email"] = card.xpath('.//*[@class="storeCard__email"]/a/@href').get("").replace("mailto:", "")
            item["image"] = response.urljoin(card.xpath(".//figure//img/@src").get())
            item["website"] = response.urljoin(card.xpath('.//a[contains(@class, "storeCard__moreLink")]/@href').get())

            apply_category(Categories.SHOP_SUPERMARKET, item)

            yield response.follow(item["website"], self.parse_hours, cb_kwargs={"item": item})

    def parse_hours(self, response: Response, item: Feature) -> Any:
        hours = " ".join(" ".join(response.xpath('//*[@class="storeHours__block"]//text()').getall()).split())
        item["opening_hours"] = OpeningHours()
        item["opening_hours"].add_ranges_from_string(
            hours, DAYS_GR, delimiters=DELIMITERS_EN + ["έως"], closed=["κλειστά"]
        )
        yield item
