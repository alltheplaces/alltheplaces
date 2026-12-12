from typing import Iterable

import chompjs
from scrapy import Request
from scrapy.http import Response, TextResponse

from locations.hours import OpeningHours
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider


class BiltemaSpider(JSONBlobSpider):
    name = "biltema"
    item_attributes = {"brand": "Biltema", "brand_wikidata": "Q3355552"}
    start_urls = [
        "https://www.biltema.dk/en-dk",
        "https://www.biltema.fi/en-fi",
        "https://www.biltema.no/en-no",
        "https://www.biltema.se/en-se",
    ]
    name_is_branch = True

    def extract_json(self, response: TextResponse) -> list[dict]:
        return chompjs.parse_js_object(response.text.split("window.storeData = window.storeData || ", 1)[1])

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature | Request]:
        # openDate is only set for stores that have not opened yet; the web shop has no coordinates.
        if feature["openDate"] or not feature["latitude"]:
            return
        item["street_address"] = item.pop("addr_full")
        # Danish and Finnish stores all list the national customer service address.
        if item["email"].startswith(("asiakaspalvelu@", "kundeservice@")):
            item["email"] = None
        if item["website"]:
            yield Request(item["website"], callback=self.parse_hours, cb_kwargs={"item": item})
        else:
            yield item

    def parse_hours(self, response: Response, item: Feature) -> Iterable[Feature]:
        item["opening_hours"] = OpeningHours()
        for row in response.xpath('//ul[@class="store__openinghours"]/li'):
            item["opening_hours"].add_ranges_from_string(" ".join(row.xpath("./span/text()").getall()))
        yield item
