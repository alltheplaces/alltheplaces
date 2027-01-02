import json
from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider
from locations.user_agents import BROWSER_DEFAULT


class PrimorSpider(JSONBlobSpider):
    name = "primor"
    item_attributes = {"brand": "Primor", "brand_wikidata": "Q101113141"}
    allowed_domains = ["www.primor.eu", "pt.primor.eu", "it.primor.eu"]
    start_urls = [
        "https://www.primor.eu/es_es/storelocator/index/ajax/",
        "https://pt.primor.eu/pt_pt/storelocator/index/ajax/",
        "https://it.primor.eu/it_it/storelocator/index/ajax/",
    ]
    locations_key = "data"
    drop_attributes = {"phone", "email"}
    custom_settings = {"USER_AGENT": BROWSER_DEFAULT}

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        item["ref"] = feature["store_id_erp"]
        item.pop("name", None)
        item["street_address"] = ", ".join(feature["address"])
        item["country"] = {"EA": "ES", "IC": "ES"}.get(feature["country_id"], feature["country_id"])
        item["opening_hours"] = OpeningHours()
        for rule in json.loads(feature["storetime"]):
            item["opening_hours"].add_range(
                rule["days"],
                f"{rule['open_hour']}:{rule['open_minute'].zfill(2)}",
                f"{rule['close_hour']}:{rule['close_minute'].zfill(2)}",
                time_format="%H:%M",
            )
        apply_category(Categories.SHOP_COSMETICS, item)
        yield item
