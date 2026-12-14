import base64
import json
from typing import AsyncIterator, Iterable

from scrapy.http import JsonRequest, TextResponse

from locations.categories import Categories, apply_category
from locations.hours import DAYS_3_LETTERS, OpeningHours
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider


class DeichmannSpider(JSONBlobSpider):
    name = "deichmann"
    DEICHMANN = {
        "brand": "Deichmann",
        "brand_wikidata": "Q664543",
        "name": "Deichmann",
        "website": "https://www.deichmann.com",
    }
    DOSENBACH = {
        "brand": "Dosenbach",
        "brand_wikidata": "Q2677329",
        "name": "Dosenbach",
        "website": "https://www.dosenbach.ch",
    }
    VANHAREN_BE = {
        "brand": "vanHaren",
        "brand_wikidata": "Q62390668",
        "name": "vanHaren",
        "website": "https://www.vanharen.be",
    }
    VANHAREN_NL = {
        "brand": "vanHaren",
        "brand_wikidata": "Q62390668",
        "name": "vanHaren",
        "website": "https://www.vanharen.nl",
    }
    # Storefront context, Scayle shop ID, shared attributes
    SHOPS = {
        "bg-bg": (10004, DEICHMANN),
        "bs-ba": (10017, DEICHMANN),
        "cs-cz": (10002, DEICHMANN),
        "da-dk": (10009, DEICHMANN),
        "de-at": (10032, DEICHMANN),
        "de-ch": (10082, DOSENBACH),
        "de-de": (10089, DEICHMANN),
        "en-gb": (10087, DEICHMANN),
        "es-es": (10005, DEICHMANN),
        "fr-fr": (10008, DEICHMANN),
        "hr-hr": (10099, DEICHMANN),
        "hu-hu": (10079, DEICHMANN),
        "it-it": (10007, DEICHMANN),
        "lt-lt": (10038, DEICHMANN),
        "nl-be": (10096, VANHAREN_BE),
        "nl-nl": (10094, VANHAREN_NL),
        "pl-pl": (10035, DEICHMANN),
        "pt-pt": (10006, DEICHMANN),
        "ro-ro": (10003, DEICHMANN),
        "sk-sk": (10001, DEICHMANN),
        "sl-si": (10103, DEICHMANN),
        "sr-rs": (10019, DEICHMANN),
        "sv-se": (10015, DEICHMANN),
        "tr-tr": (10041, DEICHMANN),
    }
    locations_key = "shops"

    async def start(self) -> AsyncIterator[JsonRequest]:
        for context, (shop_id, brand_attributes) in self.SHOPS.items():
            # Same URL for every country: the shop is selected by the X-Charybdis header only
            yield JsonRequest(
                url="https://api.deichmann.com/dse-pl-prd-stor-we-char/v1/v1/stores/",
                headers={"X-Charybdis": base64.b64encode(json.dumps({"scayleShopId": shop_id}).encode()).decode()},
                meta={"context": context, "brand_attributes": brand_attributes},
                dont_filter=True,
            )

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        brand_attributes = response.meta["brand_attributes"]
        ref = feature.get("referenceKey")
        if not ref or not feature.get("isActive"):
            return
        item["ref"] = ref
        if name := item.pop("name", None):
            item["branch"] = name.removesuffix(f" - {ref}")
        item.update(brand_attributes)
        item["phone"] = (feature.get("customData") or {}).get("storePhoneNumber")
        item["website"] = f"{brand_attributes['website']}/{response.meta['context']}/storefinder/{ref}"

        opening_times = feature.get("openingTimes") or {}
        if any(opening_times.get(day.lower()) for day in DAYS_3_LETTERS):
            item["opening_hours"] = OpeningHours()
            for day in DAYS_3_LETTERS:
                ranges = opening_times.get(day.lower())
                if ranges == []:
                    item["opening_hours"].set_closed(day)
                for time_range in ranges or []:
                    item["opening_hours"].add_range(day, time_range.get("timeFrom"), time_range.get("timeUntil"))

        apply_category(Categories.SHOP_SHOES, item)
        yield item
