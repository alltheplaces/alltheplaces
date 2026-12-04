from urllib.parse import urlparse

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours
from locations.json_blob_spider import JSONBlobSpider
from locations.pipelines.address_clean_up import merge_address_lines
from locations.pipelines.check_item_properties import CheckItemPropertiesPipeline


class HarleyDavidsonSpider(JSONBlobSpider):
    name = "harley_davidson"
    item_attributes = {"brand": "Harley-Davidson", "brand_wikidata": "Q192814"}
    start_urls = [
        "https://www.harley-davidson.com/dealerservices/services/rest/dealers/proximitySearch.json?_type=json&size=5000&latlng=0,0&miles=15000&locale=en/us&country="
    ]
    locations_key = ["dealerResponse", "dealers"]
    custom_settings = {"ROBOTSTXT_OBEY": False}

    def pre_process_data(self, feature):
        feature.update(feature.pop("contact"))
        feature["street_address"] = merge_address_lines([feature["address1"], feature.get("address2")])

    def post_process_item(self, item, response, feature):
        offerings = feature["offerings"]
        # Licensees and other non-retail entries offer nothing
        if not any(offerings.values()):
            return
        if offerings["hasMotorCycles"] or offerings["hasHDService"]:
            apply_category(Categories.SHOP_MOTORCYCLE, item)
        else:
            apply_category(Categories.SHOP_CLOTHES, item)
        # A few dealer websites are malformed in the source, e.g. "http:////hdorleans.com/"
        website = item.get("website")
        if website and not CheckItemPropertiesPipeline._is_valid_hostname(urlparse(website).hostname):
            item["website"] = None
        item["opening_hours"] = OpeningHours()
        item["opening_hours"].add_ranges_from_string(feature["hours"].get("dealerHours", ""))
        yield item
