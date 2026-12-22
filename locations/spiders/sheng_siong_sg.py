import json
from typing import Iterable

from scrapy.http import TextResponse

from locations.hours import DAYS, OpeningHours
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider
from locations.pipelines.address_clean_up import merge_address_lines


class ShengSiongSGSpider(JSONBlobSpider):
    name = "sheng_siong_sg"
    item_attributes = {"brand": "Sheng Siong", "brand_wikidata": "Q3481878"}
    start_urls = ["https://corporate.shengsiong.com.sg/store-locator/"]

    def extract_json(self, response: TextResponse) -> list[dict]:
        return json.loads(response.xpath('//div[@id="outlet-names"]/@data-outlets').get())

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        # "url" is a slug, not a link.
        item["ref"] = item.pop("website")
        item["branch"] = feature["post_title"]
        item["street_address"] = merge_address_lines([item.pop("addr_full"), feature["address2"]])
        item["opening_hours"] = OpeningHours()
        hours = feature["opening_hours"].lower()
        if "24 hours" in hours:
            item["opening_hours"].add_days_range(DAYS, "00:00", "23:59")
        else:
            item["opening_hours"].add_ranges_from_string("Mon-Sun " + hours.removeprefix("open "))
        yield item
