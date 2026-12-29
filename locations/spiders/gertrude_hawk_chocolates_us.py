import re
from typing import AsyncIterator, Iterable

import chompjs
from scrapy import Request, Selector
from scrapy.http import TextResponse

from locations.items import Feature
from locations.storefinders.amasty_store_locator import AmastyStoreLocatorSpider


class GertrudeHawkChocolatesUSSpider(AmastyStoreLocatorSpider):
    name = "gertrude_hawk_chocolates_us"
    item_attributes = {"brand": "Gertrude Hawk Chocolates", "brand_wikidata": "Q5553326"}
    start_urls = ["https://gertrudehawkchocolates.com/find_a_store"]

    async def start(self) -> AsyncIterator[Request]:
        # robots.txt disallows /amlocator/, but the store finder page embeds the same JSON
        yield Request(self.start_urls[0])

    def parse(self, response: TextResponse) -> Iterable[Feature]:
        locations = chompjs.parse_js_object(response.text[response.text.index("jsonLocations: ") :])
        yield from self.parse_features(locations["items"])

    def post_process_item(self, item: Feature, feature: dict, popup_html: Selector) -> Iterable[Feature]:
        item["branch"] = item.pop("name")
        # The popup lists "City: ... Zip: ... Address: ... State: ..." as plain text
        popup_text = " ".join(popup_html.xpath("//text()").getall())
        fields = dict(re.findall(r"(City|Zip|Address|State): ([^:]+?)\s*(?=\w+:|$)", popup_text))
        item["city"] = fields.get("City")
        item["postcode"] = fields.get("Zip")
        item["street_address"] = fields.get("Address")
        item["state"] = fields.get("State")
        yield item
