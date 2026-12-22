from locations.categories import Categories, apply_category
from locations.hours import DAYS, OpeningHours
from locations.json_blob_spider import JSONBlobSpider


class NaturalsINSpider(JSONBlobSpider):
    name = "naturals_in"
    item_attributes = {"brand": "Naturals", "brand_wikidata": "Q24439154"}
    start_urls = ["https://naturalicecreams.in/find-stores.php"]

    def post_process_item(self, item, response, location):
        if location["firm_name"] != location["city"]:
            item["branch"] = location["firm_name"]

        oh = OpeningHours()
        oh.add_days_range(DAYS, location["opening_hours"], location["closing_hours"], time_format="%H:%M")
        item["opening_hours"] = oh

        apply_category(Categories.ICE_CREAM, item)

        yield item
