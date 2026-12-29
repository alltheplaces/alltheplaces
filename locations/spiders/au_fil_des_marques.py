import json
import re
from typing import Iterable

from scrapy import Request
from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import CLOSED_FR, DAYS_FR, DELIMITERS_FR, OpeningHours
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider


class AuFilDesMarquesSpider(JSONBlobSpider):
    name = "au_fil_des_marques"
    item_attributes = {"brand": "Au Fil des Marques", "brand_wikidata": "Q142527589", "name": "Au Fil des Marques"}
    start_urls = ["https://www.aufildesmarques.com/pages/nos-magasins"]

    def extract_json(self, response: TextResponse) -> list[dict]:
        return json.loads(response.xpath("//script[@data-afdm-stores]/text()").get())

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        item["branch"] = item["city"] = item.pop("name")
        item["street_address"] = item.pop("addr_full")
        item["website"] = response.urljoin(feature["url"])
        item["opening_hours"] = OpeningHours()
        item["opening_hours"].add_ranges_from_string(
            re.sub(r"(\d)h(\d)", r"\1:\2", feature["hours"]), days=DAYS_FR, delimiters=DELIMITERS_FR, closed=CLOSED_FR
        )
        apply_category(Categories.SHOP_CLOTHES, item)
        # The phone number is only on the store page
        yield Request(item["website"], callback=self.parse_phone, cb_kwargs={"item": item})

    def parse_phone(self, response: TextResponse, item: Feature) -> Iterable[Feature]:
        item["phone"] = response.xpath('//h3[text()="Téléphone"]/following-sibling::div//a/@href').get()
        yield item
