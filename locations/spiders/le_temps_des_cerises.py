from typing import Iterable

from chompjs import parse_js_object
from scrapy import Request
from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider
from locations.linked_data_parser import LinkedDataParser
from locations.pipelines.address_clean_up import merge_address_lines


class LeTempsDesCerisesSpider(JSONBlobSpider):
    name = "le_temps_des_cerises"
    item_attributes = {"brand": "Le Temps des Cerises", "brand_wikidata": "Q3228558"}
    start_urls = ["https://www.letempsdescerises.com/boutiques/"]
    requires_proxy = "FR"
    custom_settings = {"ROBOTSTXT_OBEY": False}
    name_is_branch = True

    def extract_json(self, response: TextResponse) -> list:
        script = response.xpath('//script[contains(text(), "storelocator_store_id")]/text()').get()
        return parse_js_object(script.split('"items":', 1)[1])

    def pre_process_data(self, location: dict) -> None:
        location["country"] = location.pop("country_id")
        location["website"] = f"https://www.letempsdescerises.com/boutiques/{location['url_key']}"
        address_lines = [location.pop(key) for key in ("street", "street2", "street3")]
        location["street_address"] = merge_address_lines(
            [line for line in address_lines if line and line.strip().lower() not in ("le temps des cerises", "inno")]
        )

    def post_process_item(self, item: Feature, response: TextResponse, location: dict) -> Iterable[Feature | Request]:
        if item["branch"].startswith("INNO "):
            item["name"] = "INNO"
            item["branch"] = item["branch"].removeprefix("INNO ")
        apply_category(Categories.SHOP_CLOTHES, item)
        yield Request(item["website"], meta={"item": item}, callback=self.parse_store)

    def parse_store(self, response: TextResponse) -> Iterable[Feature]:
        item = response.meta["item"]
        if ld_item := LinkedDataParser.parse(response, "LocalBusiness"):
            item["opening_hours"] = ld_item.get("opening_hours")
        yield item
