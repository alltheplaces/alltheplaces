import unicodedata

from locations.categories import Categories, apply_category, apply_yes_no
from locations.json_blob_spider import JSONBlobSpider


class AlltricksSpider(JSONBlobSpider):
    name = "alltricks"
    skip_auto_cc_domain = True
    needs_json_request = True
    start_urls = ["https://www.alltricks.fr/api/v2/trickslabs?status=accepted&proRegistration.identifyAsPartner=1"]
    custom_settings = {
        "DEFAULT_REQUEST_HEADERS": {
            "sec-ch-ua": '"Not/A)Brand";v="8", "Chromium";v="126", "Google Chrome";v="126"',
            "sec-fetch-dest": "empty",
            "sec-fetch-mode": "cors",
            "sec-fetch-site": "same-origin",
        }
    }

    def pre_process_data(self, feature):
        # Some records have zipCode and city swapped (e.g. ref 1239)
        if not feature["zipCode"].isdigit() and feature["city"].isdigit():
            feature["zipCode"], feature["city"] = feature["city"], feature["zipCode"]

    def post_process_item(self, item, response, feature):
        if feature["type"] != "fixed":
            return
        apply_category(Categories.SHOP_BICYCLE, item)
        commentary = unicodedata.normalize("NFD", (feature["commentary"] or "").lower())
        commentary = "".join(c for c in commentary if unicodedata.category(c) != "Mn")
        if any(k in commentary for k in ("repar", "entret", "maint", "revision", "montage", "prepar", "reconditionn")):
            apply_yes_no("service:bicycle:repair", item, True)
        item["street_address"] = item.pop("addr_full", None)
        if phone := feature["fixPhone"] or feature["mobilePhone"]:
            item["phone"] = phone
        if (website := item.get("website")) and "://" not in website:
            item["website"] = "https://" + website
        yield item
