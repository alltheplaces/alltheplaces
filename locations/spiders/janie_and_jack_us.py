from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider


class JanieAndJackUSSpider(JSONBlobSpider):
    name = "janie_and_jack_us"
    item_attributes = {"brand": "Janie & Jack", "brand_wikidata": "Q64449634"}
    allowed_domains = ["www.janieandjack.com"]
    start_urls = [
        "https://www.janieandjack.com/on/demandware.store/Sites-JanieAndJackSFRA-Site/en_US/Stores-FindStores?showMap=false&lat=39.8&long=-98.5&radius=3000"
    ]
    locations_key = "stores"
    name_is_branch = True

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        oh = OpeningHours()
        oh.add_ranges_from_string(feature["storeHours"].replace("</br>", "; "))
        item["opening_hours"] = oh

        apply_category(Categories.SHOP_CLOTHES, item)

        yield item
