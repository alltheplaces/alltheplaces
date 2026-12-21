import html
import re
from typing import Iterable

import chompjs
from scrapy.http import Response, TextResponse

from locations.categories import Categories, apply_category
from locations.hours import CLOSED_NO, DAYS_NO, OpeningHours
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider


class BakerHansenNOSpider(JSONBlobSpider):
    name = "baker_hansen_no"
    item_attributes = {"brand": "Baker Hansen", "brand_wikidata": "Q11960022"}
    allowed_domains = ["www.bakerhansen.no"]
    start_urls = ["https://www.bakerhansen.no/butikker/"]
    name_is_branch = True

    def extract_json(self, response: Response) -> list[dict]:
        return chompjs.parse_js_object(response.text[re.search(r"var stores_js = ", response.text).end() :])["data"]

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        item["ref"] = str(feature["post_id"])
        item["street_address"] = item.pop("street")

        hours = re.sub(r"<[^>]+>", " ", feature["opening_hours"].split("Juletider")[0])
        hours = re.sub(r"(\d{1,2})\.(\d{2})", r"\1:\2", re.sub(r"\s+", " ", html.unescape(hours)))
        item["opening_hours"] = OpeningHours()
        item["opening_hours"].add_ranges_from_string(hours, days=DAYS_NO, closed=CLOSED_NO)

        apply_category(Categories.SHOP_BAKERY, item)
        yield item
