from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, HealthcareSpecialities, apply_category, apply_healthcare_specialities
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider


class HealthscopeAUSpider(JSONBlobSpider):
    name = "healthscope_au"
    item_attributes = {"operator": "Healthscope", "operator_wikidata": "Q5691366"}
    allowed_domains = ["healthscopeassist.com.au"]
    start_urls = ["https://healthscopeassist.com.au/getBoundedSites.asp?n=90&e=180&s=-90&w=-180&u=ALL&x="]
    locations_key = "data"
    requires_proxy = "AU"

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        if item["name"] == "Independence Services" or feature.get("latitude") == 0 or feature.get("longitude") == 0:
            return  # Not a hospital.

        item["ref"] = feature["site_id"]
        item["street_address"] = item.pop("addr_full", None)

        if item["website"].startswith("www."):
            item["website"] = "https://" + item["website"]
        elif not item["website"].startswith("http"):
            item.pop("website", None)  # Not a valid website - ignore.

        if feature.get("ed_wait_info"):
            item["extras"]["emergency"] = "yes"
            apply_healthcare_specialities([HealthcareSpecialities.EMERGENCY], item)
        else:
            item["extras"]["emergency"] = "no"
        apply_category(Categories.HOSPITAL, item)
        yield item
