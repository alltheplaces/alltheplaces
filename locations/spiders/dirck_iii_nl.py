import json
from typing import Any, AsyncIterator, Iterable

from scrapy import Request, Selector
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import DAYS_NL, OpeningHours
from locations.items import Feature
from locations.storefinders.amasty_store_locator import AmastyStoreLocatorSpider
from locations.user_agents import BROWSER_DEFAULT


class DirckIiiNLSpider(AmastyStoreLocatorSpider):
    name = "dirck_iii_nl"
    item_attributes = {"brand": "Dirck III", "brand_wikidata": "Q109188079"}
    start_urls = ["https://www.dirckiii.nl/winkels"]
    custom_settings = {"USER_AGENT": BROWSER_DEFAULT}

    async def start(self) -> AsyncIterator[Request]:
        yield Request(self.start_urls[0])

    def parse(self, response: Response, **kwargs: Any) -> Any:
        locations = response.xpath('//script[contains(text(), "jsonLocations")]/text()').re_first(
            r"jsonLocations: ({.+}),"
        )
        yield from self.parse_features(json.loads(locations)["items"])

    def post_process_item(self, item: Feature, feature: dict, popup_html: Selector) -> Iterable[Request]:
        item["branch"] = item.pop("name")
        for line in popup_html.xpath('//div[@class="amlocator-info-popup"]/text()').getall():
            label, _, value = line.strip().partition(": ")
            if label == "Adres":
                item["street_address"] = value
            elif label == "Postcode":
                item["postcode"] = value
            elif label == "Plaats":
                item["city"] = value
        # The opening hours and phone number are on the store page
        yield Request(item["website"], callback=self.parse_store, cb_kwargs={"item": item})

    def parse_store(self, response: Response, item: Feature) -> Iterable[Feature]:
        item["phone"] = response.xpath('//a[starts-with(@href, "tel:")]/@href').get()
        item["opening_hours"] = OpeningHours()
        for row in response.xpath('//div[contains(@class, "amlocator-row")]'):
            day = DAYS_NL.get(row.xpath('normalize-space(.//span[contains(@class, "-day")])').get())
            times = row.xpath('normalize-space(.//span[contains(@class, "-time")])').get()
            if not day:
                continue
            if " - " in times:
                item["opening_hours"].add_range(day, *times.split(" - ", 1))
            else:
                item["opening_hours"].set_closed(day)
        apply_category(Categories.SHOP_ALCOHOL, item)
        yield item
