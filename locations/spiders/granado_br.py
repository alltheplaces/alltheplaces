import re

import chompjs
from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import DAYS_PT, OpeningHours, sanitise_day
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider


class GranadoBRSpider(JSONBlobSpider):
    name = "granado_br"
    item_attributes = {"brand": "Granado", "brand_wikidata": "Q9698089", "name": "Granado"}
    start_urls = ["https://www.granado.com.br/granado/lojas"]
    requires_proxy = "BR"
    name_is_branch = True

    def extract_json(self, response: TextResponse) -> list:
        # The store list is a JavaScript literal with "$R[n]=" reference assignments
        script = re.sub(r"\$R\[\d+\]=", "", response.text)
        # chompjs can return a bare null as the string "null"
        script = re.sub(r":null\b", ':""', script)
        return chompjs.parse_js_object(script[script.index('[{code:"') :])

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict):
        item["ref"] = feature["code"]
        item["street_address"] = item.pop("street")
        item["phone"] = "; ".join(feature["phones"])
        # isOpen is minified: !0 is true, !1 is false
        if any(day["isOpen"] == "!0" for day in feature["hours"]):
            item["opening_hours"] = oh = OpeningHours()
            for day in feature["hours"]:
                if day["isOpen"] == "!0":
                    oh.add_range(sanitise_day(day["day"], DAYS_PT), day["open"], day["close"])
                else:
                    oh.set_closed(sanitise_day(day["day"], DAYS_PT))
        apply_category(Categories.SHOP_PERFUMERY, item)
        yield item
