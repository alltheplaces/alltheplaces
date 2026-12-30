import re
from datetime import datetime
from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import DAYS_DE, OpeningHours
from locations.items import Feature, set_closed, set_temporarily_closed
from locations.json_blob_spider import JSONBlobSpider


class BueschDESpider(JSONBlobSpider):
    name = "buesch_de"
    item_attributes = {"brand": "Büsch", "brand_wikidata": "Q106823554"}
    start_urls = ["https://www.baeckerei-buesch.de/fachgeschaefte/json"]
    locations_key = "dealers"
    name_is_branch = True

    def pre_process_data(self, feature: dict) -> None:
        feature["street_address"] = feature.pop("address")
        feature["city"] = feature.pop("place")

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        if item.get("branch") == "Bäckerei Büsch":
            item.pop("branch", None)
        hours = re.sub(r"So\s*-?/\s*Feiertag", "So", feature["opening_hours"])
        hours = re.sub(r"(\d:\d\d)\s+:\s+(\d)", r"\1-\2", hours)
        if ":" in hours:
            item["opening_hours"] = OpeningHours()
            item["opening_hours"].add_ranges_from_string(hours, days=DAYS_DE)
        elif "vorübergehend" in hours:
            set_temporarily_closed(item)
        elif closed_since := re.search(r"geschlossen seit (\d{2}\.\d{2}\.\d{4})", hours, flags=re.IGNORECASE):
            set_closed(item, datetime.strptime(closed_since.group(1), "%d.%m.%Y"))
        else:
            set_closed(item)
        apply_category(Categories.SHOP_BAKERY, item)
        yield item
