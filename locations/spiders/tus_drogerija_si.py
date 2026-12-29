from locations.categories import Categories, apply_category
from locations.hours import DAYS_3_LETTERS, OpeningHours
from locations.json_blob_spider import JSONBlobSpider


class TusDrogerijaSISpider(JSONBlobSpider):
    name = "tus_drogerija_si"
    item_attributes = {"brand": "Tuš drogerija"}
    start_urls = ["https://www.tusdrogerija.si/api/store"]
    name_is_branch = True

    def post_process_item(self, item, response, feature):
        if not feature["active"]:
            return
        item["branch"] = item["branch"].removeprefix("Tuš drogerija ")
        item["lat"], item["lon"] = feature["y"], feature["x"]
        item["street_address"] = item.pop("street").split(",")[0]
        item["postcode"] = feature["post"]
        item["website"] = f"https://www.tusdrogerija.si/poslovalnica/{feature['slug']}"
        item["opening_hours"] = OpeningHours()
        for day in DAYS_3_LETTERS:
            hours = feature[f"work{day}"]
            if hours == "00:00 - 00:00":
                item["opening_hours"].set_closed(day)
            else:
                item["opening_hours"].add_range(day, *hours.split(" - "))
        apply_category(Categories.SHOP_CHEMIST, item)
        yield item
