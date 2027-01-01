from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider
from locations.name_suggestion_index import NSI
from locations.pipelines.apply_nsi_categories import ApplyNSICategoriesPipeline

BRANDS = {
    "ALSUPER": "Alsuper",
    "ALSUPER_PLUS": "Alsuper Plus",
    "FRESH_MARKET": "Alsuper Fresh Market",
}


class AlsuperMXSpider(JSONBlobSpider):
    name = "alsuper_mx"
    item_attributes = {"brand": "Alsuper", "brand_wikidata": "Q6051516"}
    allowed_domains = ["prod.alsuperapi.com"]
    start_urls = ["https://prod.alsuperapi.com/stores?state=&city=&store_type=&delivery=&ecommerce=&plaza="]
    locations_key = "data"

    def pre_process_data(self, feature: dict) -> None:
        feature["id"] = feature.pop("branch_id")
        feature["lat"], feature["lon"] = feature.pop("geozone").split(", ")
        city, _, state = feature["city"].replace("PARRALIGNACIO ZARA", "PARRAL").partition(",")
        feature["city"] = " ".join(city.split()).title()
        feature["state"] = " ".join(state.split()).title()

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        name = BRANDS[feature["store_type"]]
        item["branch"] = item.pop("name").removeprefix(name).strip()
        item["name"] = name
        # All formats share a brand QID and category, so the NSI pipeline can't pick between them
        nsi_entry = next(e for e in NSI().iter_nsi("Q6051516") if e["tags"]["name"] == name)
        ApplyNSICategoriesPipeline.apply_nsi_tags(nsi_entry, item)
        apply_category(Categories.SHOP_SUPERMARKET, item)
        yield item
