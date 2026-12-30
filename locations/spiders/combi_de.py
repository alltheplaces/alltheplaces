from typing import Iterable

import chompjs
from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider


class CombiDESpider(JSONBlobSpider):
    name = "combi_de"
    item_attributes = {"brand": "Combi", "brand_wikidata": "Q1113618"}

    start_urls = ["https://www.combi.de/unseremaerkte/marktsuche"]

    def extract_json(self, response: TextResponse) -> dict | list[dict]:
        markets_javascript = response.xpath('//script/text()[contains(., "marketsData")]').get()
        return chompjs.parse_js_object(markets_javascript)

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        item["street_address"] = item.pop("street")
        item["website"] = response.urljoin(item["website"])
        item["phone"] = feature["phone"].replace("/", " ")
        item["name"] = None
        item["branch"] = feature["shortName"]
        oh = OpeningHours()
        for weekday, intervals in feature["openingHoursJs"].items():
            for interval in intervals:
                oh.add_range(weekday, interval["opens"], interval["closes"])
        item["opening_hours"] = oh
        apply_category(Categories.SHOP_SUPERMARKET, item)
        yield item
