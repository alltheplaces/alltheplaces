import re

import chompjs
from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours
from locations.json_blob_spider import JSONBlobSpider


class ScarFRCHSpider(JSONBlobSpider):
    name = "scar_fr_ch"
    start_urls = ["https://www.scar.fr/points-de-vente"]

    def extract_json(self, response: TextResponse) -> list[dict]:
        data_raw = response.xpath("//script[contains(text(), '\"stores\":')]/text()").get()
        return chompjs.parse_js_object(data_raw[data_raw.index('"stores":') + len('"stores":') :])

    def pre_process_data(self, feature: dict) -> None:
        address = feature["address"]
        feature["name"] = feature["companyName"]
        feature["lat"] = address["position"]["coordinates"][1]
        feature["lon"] = address["position"]["coordinates"][0]
        feature["address"] = {
            "house-number": address.get("streetNumber"),
            "street": address["route"],
            "city": address["locality"],
            "postcode": address["zipCode"],
            "country": address["country"],
        }
        phones = [p["value"] for p in feature["phone"] if p["type"] == "voice"]
        if phones:
            feature["phone"] = ";".join(phones)
        else:
            feature.pop("phone")
        websites = [w["value"] for w in feature["website"] if w.get("value")]
        if websites:
            feature["website"] = websites[0]
        else:
            feature.pop("website")

    def post_process_item(self, item, response, feature):
        apply_category(Categories.SHOP_AGRARIAN, item)
        item["ref"] = response.urljoin(feature["link"])
        metiers = {m["name"] for m in feature["customFields"].get("metiers") or []}
        agrarian = []
        if metiers & {"agriculture", "motoculture"}:
            agrarian.append("tools")
        if "pieces" in metiers:
            agrarian.append("machine_parts")
        if agrarian:
            item["extras"]["agrarian"] = ";".join(agrarian)
        email = feature["customFields"].get("eMailEntreprise")
        if email and email.get("value"):
            item["email"] = email["value"]
        oh = OpeningHours()
        for field, day in [
            ("monday", "Mo"),
            ("tuesday", "Tu"),
            ("wednesday", "We"),
            ("thursday", "Th"),
            ("friday", "Fr"),
            ("saturday", "Sa"),
            ("sunday", "Su"),
        ]:
            entry = feature["customFields"].get(field)
            if not entry or not entry.get("value"):
                continue
            value = entry["value"].strip()
            if value.lower() == "fermé":
                oh.set_closed(day)
                continue
            value = re.sub(r"(\d)h(?=\d)", r"\1:", value)
            value = re.sub(r"(\d)h\b", r"\1:00", value)
            singles = []
            for part in value.split("/"):
                if m := re.fullmatch(r"\s*(\d{1,2}:\d{2})\s*-\s*(\d{1,2}:\d{2})\s*", part):
                    oh.add_range(day, m.group(1), m.group(2))
                elif re.fullmatch(r"\s*\d{1,2}:\d{2}\s*", part):
                    singles.append(part.strip())
            if len(singles) == 2:
                oh.add_range(day, singles[0], singles[1])
        item["opening_hours"] = oh
        yield item
