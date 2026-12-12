from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider


class PulsatFRESSpider(JSONBlobSpider):
    name = "pulsat_fr_es"
    item_attributes = {"brand": "Pulsat", "brand_wikidata": "Q121323223"}
    name_is_branch = True
    start_urls = ["https://magasins.pulsat.fr/api/store-locator/search"]

    def post_process_item(self, item: Feature, response: TextResponse, location: dict) -> Iterable[Feature]:
        item["ref"] = location["slug"]
        item["website"] = response.urljoin("/" + location["slug"])
        item["street_address"] = location["addressLines"]
        oh = OpeningHours()
        for day, times in location["openingTimes"][0].items():
            if not times:
                continue
            for start, end in (r.split("-") for r in times.split(",")):
                oh.add_range(day, start, end, time_format="%H%M")
        item["opening_hours"] = oh
        branch = item["branch"]
        for prefix in ("PULSAT ", "Pulsat "):
            if branch.startswith(prefix):
                branch = branch[len(prefix) :]
                break
        if branch != item["branch"]:
            item["branch"] = branch
        apply_category(Categories.SHOP_ELECTRONICS, item)
        yield item
