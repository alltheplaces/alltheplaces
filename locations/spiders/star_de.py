from typing import Iterable

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.yext_answers import YextAnswersSpider


class StarDESpider(YextAnswersSpider):
    name = "star_de"
    endpoint = "https://prod-cdn.eu.yextapis.com/v2/accounts/me/search/vertical/query"
    experience_key = "locator-1"
    api_key = "5bcefd89ce937f1674675aab72bd518a"
    locale = "de"

    STAR = {"brand": "star", "brand_wikidata": "Q89432390"}
    ORLEN = {"brand": "Orlen", "brand_wikidata": "Q971649"}
    ORLEN_EXPRESS = {"brand": "Orlen express", "brand_wikidata": "Q971649"}

    def parse_item(self, location: dict, item: Feature) -> Iterable[Feature]:
        # "star Tankstelle", "ORLEN Tankstelle", "ORLEN express Automatentankstelle", "ORLEN Charge Ladestation"
        name = item.pop("name", None) or ""
        if name.startswith("star "):
            item.update(self.STAR)
            apply_category(Categories.FUEL_STATION, item)
        elif name.lower().startswith("orlen charge"):
            item.update(self.ORLEN)
            # Not in NSI, so the name is not filled in.
            item["name"] = "ORLEN Charge"
            # A central hotline, the same for every charging site.
            item["phone"] = None
            apply_category(Categories.CHARGING_STATION, item)
        elif name.startswith("ORLEN express"):
            item.update(self.ORLEN_EXPRESS)
            # Unattended; almost all list the same central hotline.
            item["phone"] = None
            apply_category(Categories.FUEL_STATION, item)
        elif name.startswith("ORLEN"):
            item.update(self.ORLEN)
            apply_category(Categories.FUEL_STATION, item)
        else:
            self.crawler.stats.inc_value(f"atp/{self.name}/unknown_type/{name}")
            return
        yield item
