from typing import Iterable

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.yext_answers import YextAnswersSpider


class LovesacUSSpider(YextAnswersSpider):
    name = "lovesac_us"
    item_attributes = {"brand": "LoveSac", "brand_wikidata": "Q6690181"}
    endpoint = "https://cdn.yextapis.com/v2/accounts/me/search/vertical/query"
    api_key = "45cba6714b68388cd2469d3a9b5410fc"
    experience_key = "locator-1934991a-15d0-466b-9657-ee889ef8b80d"

    def parse_item(self, location: dict, item: Feature) -> Iterable[Feature]:
        if item.get("email"):
            item["email"] = ";".join(e for e in item["email"].split(";") if e != "customerlove@lovesac.com") or None
        if slug := location.get("slug"):
            item["website"] = f"https://www.lovesac.com/showroomlocator/{slug}"
        apply_category(Categories.SHOP_FURNITURE, item)
        yield item
