from locations.categories import apply_category
from locations.hours import OpeningHours
from locations.json_blob_spider import JSONBlobSpider
from locations.pipelines.address_clean_up import merge_address_lines


class AcuitisSpider(JSONBlobSpider):
    name = "acuitis"
    item_attributes = {"name": "Acuitis", "brand": "Acuitis", "brand_wikidata": "Q123571368"}
    start_urls = ["https://sl.heron-colibri.fr/api/stores?entity=acuitis&include=custom"]
    name_is_branch = True
    locations_key = "stores"

    def post_process_item(self, item, response, location):
        if location["address"]["country"] != "France":
            return
        item["branch"] = item["branch"].removeprefix("Acuitis ")
        item["lat"] = location["coordinates"]["lat"]
        item["lon"] = location["coordinates"]["lng"]
        item["street_address"] = merge_address_lines([location["address"]["line1"], location["address"]["complement"]])
        item["city"] = location["address"]["city"]
        item["postcode"] = location["address"]["postalCode"]
        page_url = location["links"]["pageUrl"]
        item["website"] = page_url if page_url.startswith("https://") else f"https://{page_url}"
        hours = location.get("hours")
        if hours:
            oh = OpeningHours()
            for day, day_hours in hours.items():
                if not day_hours["open"]:
                    oh.set_closed(day)
                for session in (day_hours["morning"], day_hours["afternoon"]):
                    if session:
                        oh.add_range(day, session["start"], session["end"])
            item["opening_hours"] = oh
        apply_category({"shop": "optician;hearing_aids"}, item)
        yield item
