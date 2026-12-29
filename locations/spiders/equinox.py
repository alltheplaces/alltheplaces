from typing import Any, AsyncIterator
from urllib.parse import urljoin

from scrapy import Spider
from scrapy.http import Request, Response

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.user_agents import BROWSER_DEFAULT


class EquinoxSpider(Spider):
    name = "equinox"
    item_attributes = {"brand": "Equinox", "brand_wikidata": "Q5384535"}
    allowed_domains = ["cdn.contentful.com"]
    start_url = "https://cdn.contentful.com/spaces/drib7o8rcbyf/environments/master/entries?content_type=club&include=3"
    custom_settings = {"USER_AGENT": BROWSER_DEFAULT}

    headers = {
        "Authorization": "Bearer jQC0m25d6MdSBGuBMFANzxpuWt5O_sdQOIYfLpqxcAI",
        "X-Contentful-User-Agent": "sdk contentful.js/0.0.0-determined-by-semantic-release; platform browser; os Windows;",
        "Origin": "https://www.equinox.com",
    }

    async def start(self) -> AsyncIterator[Request]:
        yield Request(self.start_url, callback=self.parse, headers=self.headers, meta={"skip": 0})

    def parse(self, response: Response, **kwargs: Any) -> Any:
        data = response.json()
        for item in data["items"]:
            fields = item["fields"]
            feature = Feature(
                branch=fields["name"].removeprefix("Equinox "),
                street_address=fields["address"],
                city=fields["city"],
                state=fields["state"],
                postcode=fields["zip"],
                country=fields["country"],
                phone=fields["phoneNumber"],
                ref=fields["facilityId"],
                website=urljoin("https://www.equinox.com/", fields["clubDetailPageURL"]),
            )
            apply_category(Categories.GYM, feature)
            yield feature
        records_read = data["skip"] + data["limit"]
        if records_read < data["total"]:
            yield Request(
                f"{self.start_url}&skip={records_read}",
                callback=self.parse,
                headers=self.headers,
            )
