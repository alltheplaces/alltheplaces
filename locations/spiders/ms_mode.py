from locations.categories import Categories, apply_category
from locations.hours import DAYS_NL, OpeningHours
from locations.json_blob_spider import JSONBlobSpider
from locations.pipelines.address_clean_up import merge_address_lines


class MsModeSpider(JSONBlobSpider):
    name = "ms_mode"
    item_attributes = {"name": "MS Mode", "brand": "MS Mode", "brand_wikidata": "Q6718117"}
    start_urls = ["https://www.msmode.nl/on/demandware.store/Sites-MSMode-Site/nl_NL/Stores-FindStores"]
    locations_key = "stores"
    name_is_branch = True

    def post_process_item(self, item, response, feature):
        item["street_address"] = merge_address_lines(
            [feature["address1"].removeprefix(". ").removeprefix("0 "), feature["address2"]]
        )
        if "storeHours" in feature:
            item["opening_hours"] = OpeningHours()
            item["opening_hours"].add_ranges_from_string(feature["storeHours"].replace("<br>", ";"), days=DAYS_NL)
        apply_category(Categories.SHOP_CLOTHES, item)
        yield item
