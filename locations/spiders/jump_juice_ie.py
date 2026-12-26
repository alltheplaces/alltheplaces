from typing import Any

from locations.categories import Categories, apply_category
from locations.json_blob_spider import JSONBlobSpider


class JumpJuiceIESpider(JSONBlobSpider):
    name = "jump_juice_ie"
    item_attributes = {"brand": "Jump Juice", "brand_wikidata": "Q118139675"}
    start_urls = [
        "https://www.jumpjuicebar.com/index.php?hcs=locatoraid&hcrand=8102&hca=search%3Asearch%2F%2Fproduct%2F%2Flat%2F%2Flng%2F%2Flimit%2F2000%2Fsort%2Fname"
    ]
    locations_key = "results"
    drop_attributes = {"name", "phone"}

    def pre_process_data(self, location: dict, **kwargs: Any) -> None:
        location["county"] = location.pop("country")
        location["street_address"] = ", ".join(
            part for part in [location.pop("street1"), location.pop("street2")] if part
        )
        location.pop("address")

    def post_process_item(self, item, response, location):
        apply_category(Categories.FAST_FOOD, item)
        yield item
