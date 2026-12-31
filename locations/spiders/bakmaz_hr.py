from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import DAYS_HR, OpeningHours
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider


class BakmazHRSpider(JSONBlobSpider):
    name = "bakmaz_hr"
    item_attributes = {"brand": "Bakmaz", "brand_wikidata": "Q65132948"}
    start_urls = ["https://bakmaz.hr/sadrzaj.json"]
    locations_key = "prodavaonice"

    def pre_process_data(self, feature: dict) -> None:
        feature["ref"] = feature.pop("sifra")
        feature["name"] = feature.pop("naziv")

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        item["branch"] = item.pop("name").removeprefix("Bakmaz ")
        item["street_address"] = feature["adresa"]
        item["city"] = feature["grad"]
        item["website"] = f"https://bakmaz.hr/prodajna-mjesta/{feature['slug']}"
        if hours := feature.get("radnoVrijeme"):
            item["opening_hours"] = OpeningHours()
            item["opening_hours"].add_ranges_from_string(hours, days=DAYS_HR)
        apply_category(Categories.SHOP_CONVENIENCE, item)
        yield item
