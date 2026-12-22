import html
import json
from typing import Any

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.user_agents import BROWSER_DEFAULT


class HostellingScotlandSpider(Spider):
    name = "hostelling_scotland"
    item_attributes = {"brand": "Hostelling Scotland", "brand_wikidata": "Q7438052", "country": "GB"}
    start_urls = ["https://hostellingscotland.org.uk/our-hostels/search/"]
    custom_settings = {"USER_AGENT": BROWSER_DEFAULT}

    def parse(self, response: Response, **kwargs: Any) -> Any:
        for location in json.loads(response.xpath('//script[@id="hostel-data"]/text()').get()):
            yield response.follow(
                location["url"],
                callback=self.parse_hostel,
                meta={"name": location["name"], "lat": location["lat"], "lon": location["lng"]},
            )

    def parse_hostel(self, response: Response, **kwargs: Any) -> Any:
        item = Feature()
        item["branch"] = response.meta["name"]
        item["lat"] = response.meta["lat"]
        item["lon"] = response.meta["lon"]
        item["website"] = response.url
        item["ref"] = response.url
        item.update(self.item_attributes)

        item["addr_full"] = response.xpath('normalize-space(//*[@id="hostelAddress"]//a[@href="#hostelMap"])').get()

        # Phone: href="tel:..." (HTML entity encoded)
        phone_href = response.xpath('//a[starts-with(@href, "tel:")]/@href').get("")
        if phone_href:
            phone = html.unescape(phone_href[4:]).strip()
            if phone:
                item["phone"] = phone

        # Email
        email_href = response.xpath('//a[starts-with(@href, "mailto:")]/@href').get("")
        if email_href:
            item["email"] = email_href[7:].strip()

        apply_category(Categories.TOURISM_HOSTEL, item)
        yield item
