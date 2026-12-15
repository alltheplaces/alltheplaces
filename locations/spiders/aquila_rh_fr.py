from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider


class AquilaRhFRSpider(JSONBlobSpider):
    name = "aquila_rh_fr"
    item_attributes = {"brand": "Aquila RH", "brand_wikidata": "Q138796159"}
    start_urls = ["https://www.aquila-rh.com/agencies_data.json"]

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        # The Marmande agency reuses the Agen agency's id
        item["ref"] = feature["url"]
        item["phone"] = feature["phone"].split("F.")[0]
        item["branch"] = item.pop("name").removeprefix("Agence ").removeprefix("Aquila RH ")
        apply_category(Categories.OFFICE_EMPLOYMENT_AGENCY, item)
        yield item
