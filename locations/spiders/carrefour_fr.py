import re

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.woosmap import WoosmapSpider

CARREFOUR_SUPERMARKET = {
    "brand": "Carrefour",
    "brand_wikidata": "Q217599",
    "category": Categories.SHOP_SUPERMARKET,
}

CARREFOUR_MARKET = {
    "brand": "Carrefour Market",
    "brand_wikidata": "Q2689639",
    "category": Categories.SHOP_SUPERMARKET,
}
CARREFOUR_CONTACT = {
    "brand": "Carrefour Contact",
    "brand_wikidata": "Q2940188",
    "category": Categories.SHOP_CONVENIENCE,
}
CARREFOUR_EXPRESS = {
    "brand": "Carrefour Express",
    "brand_wikidata": "Q2940190",
    "category": Categories.SHOP_CONVENIENCE,
}
CARREFOUR_CITY = {
    "brand": "Carrefour City",
    "brand_wikidata": "Q2940187",
    "category": Categories.SHOP_CONVENIENCE,
}


class CarrefourFRSpider(WoosmapSpider):
    name = "carrefour_fr"
    item_attributes = {"brand": "Carrefour", "brand_wikidata": "Q217599"}

    key = "woos-26fe76aa-ff24-3255-b25b-e1bde7b7a683"
    origin = "https://www.carrefour.fr"

    brands = {
        "MARKET": CARREFOUR_MARKET,
        "CARREFOUR": CARREFOUR_SUPERMARKET,
        "CARREFOUR CITY": CARREFOUR_CITY,
        "CARREFOUR CONTACT": CARREFOUR_CONTACT,
        "CARREFOUR EXPRESS": CARREFOUR_EXPRESS,
        "CARREFOUR MARKET": CARREFOUR_MARKET,
        "CARREFOUR MONTAGNE": {
            "brand": "Carrefour Montagne",
            "brand_wikidata": "Q2940193",
            "category": Categories.SHOP_CONVENIENCE,
        },
        "BON APP": {
            "brand": "Bon App!",
            "brand_wikidata": "Q90153100",
            "category": Categories.SHOP_CONVENIENCE,
        },
        "POTAGER CITY": {
            "brand": "Potager City",
            "brand_wikidata": "Q60964464",
            "category": Categories.SHOP_GREENGROCER,
        },
    }

    # "Station Service Carrefour - Rambouillet", "Carrefour City Buxerolles", "Express Lunel"
    branch_prefix = re.compile(
        r"^(?:Station Service Carrefour|Parapharmacie)?[\s-]*(?:Carrefour\s+)?"
        r"(?:Po?r?tager City|Bon App|City|Express|Market|Contact|Montagne|Traiteur)?\b[\s-]*",
        re.IGNORECASE,
    )

    def parse_item(self, item, feature, **kwargs):
        name = item.pop("name", None) or ""
        item["branch"] = self.branch_prefix.sub("", name) or None
        store_types = feature.get("properties").get("types", [])
        if store_types:
            parse_brand_and_category_from_mapping(item, store_types[0], self.brands)
            item["extras"]["store_type"] = store_types[0]
        # Unfortunately the "types" is often missing
        elif "Parapharmacie" in name:
            # Not in NSI, so the name is not filled in.
            item["name"] = "Parapharmacie Carrefour"
            apply_category(Categories.PHARMACY, item)
        elif "Station Service Carrefour" in name:
            apply_category(Categories.FUEL_STATION, item)
        else:
            # Longest first, as "Carrefour" is in every brand name.
            for brand in sorted(self.brands.values(), key=lambda brand: len(brand["brand"]), reverse=True):
                if brand["brand"] in name:
                    item["brand"] = brand.get("brand")
                    item["brand_wikidata"] = brand.get("brand_wikidata")
                    apply_category(brand.get("category"), item)
                    break
            else:
                # default to supermarket
                apply_category(Categories.SHOP_SUPERMARKET, item)

        yield item


def parse_brand_and_category_from_mapping(item: Feature, brand_key: str, brand_mapping: dict):
    if match := brand_mapping.get(brand_key):
        item["brand"] = match.get("brand")
        item["brand_wikidata"] = match.get("brand_wikidata")
        apply_category(match.get("category"), item)
        return True
    return False
