from typing import Iterable

import chompjs
from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider


class NozFRSpider(JSONBlobSpider):
    name = "noz_fr"
    item_attributes = {"brand": "NOZ", "brand_wikidata": "Q3345688"}
    start_urls = ["https://www.noz.fr/les-magasins-noz/"]
    name_is_branch = True

    def extract_json(self, response: TextResponse) -> list[dict]:
        return chompjs.parse_js_object(
            response.xpath('//script[contains(text(), "latlng")]/text()').re_first(r"pins: (\[(?s:.+)\])")
        )

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        item["branch"] = item["branch"].removeprefix("NOZ").strip()
        item["lat"], item["lon"] = feature["latlng"]
        address = response.xpath(f'//div[@data-id="{feature["id"]}"]//strong')
        item["street_address"] = address.xpath("./text()").get()
        item["phone"] = address.xpath('./text()[last()][starts-with(., "0")]').get()
        if feature["zip"]:
            item["postcode"] = feature["zip"].zfill(5)
        apply_category(Categories.SHOP_VARIETY_STORE, item)
        yield item
