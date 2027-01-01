import json
import re

import phonenumbers

from locations.categories import Categories, apply_category
from locations.hours import DAYS_ES, DELIMITERS_ES, OpeningHours
from locations.items import SocialMedia, set_social_media
from locations.json_blob_spider import JSONBlobSpider
from locations.spiders.hyundai_kr import HYUNDAI_SHARED_ATTRIBUTES


class HyundaiPESpider(JSONBlobSpider):
    name = "hyundai_pe"
    item_attributes = {**HYUNDAI_SHARED_ATTRIBUTES, "name": "Hyundai"}
    start_urls = ["https://hyundai.pe/red-de-atencion/"]

    def extract_json(self, response):
        script = response.css("script#h-maps-mapa-js-before::text").get()
        return json.loads(json.loads(script.partition("=")[2].rsplit(";", 1)[0]))["maps"]

    def post_process_item(self, item, response, feature):
        if feature["id"] in {36968, 36975, 36976}:  # Also listed as Automaz Tarapoto
            return
        if feature["id"] in {14095, 30735}:  # Wigo workshops in different districts share an incorrect pin
            del item["lat"], item["lon"]

        categories = {
            "Ventas": Categories.SHOP_CAR,
            "Servicios Técnicos": Categories.SHOP_CAR_REPAIR,
            "Repuestos": Categories.SHOP_CAR_PARTS,
        }
        apply_category(categories[feature["type"]["name"]], item)
        item["operator"] = item.pop("name")
        item["addr_full"], _, details = feature["content"].replace("<br>", "\n").partition("\n")
        matches = phonenumbers.PhoneNumberMatcher(details, "PE", leniency=phonenumbers.Leniency.POSSIBLE)
        phones = "; ".join(
            phonenumbers.format_number(match.number, phonenumbers.PhoneNumberFormat.E164)
            for match in matches
            if phonenumbers.is_valid_number(match.number)
        )
        if "Solo WhatsApp" in details:
            set_social_media(item, SocialMedia.WHATSAPP, phones)
        else:
            item["phone"] = phones

        # A time range with no day names, listed above the Saturday hours, is for weekdays
        hours = re.sub(r"^(?=\d{1,2}:\d\d\s*am)", "L-V ", details.replace("SL-V", "L-V"), flags=re.MULTILINE)
        oh = OpeningHours()
        oh.add_ranges_from_string(hours, days=DAYS_ES, delimiters=DELIMITERS_ES)
        item["opening_hours"] = oh
        yield item
