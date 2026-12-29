from locations.categories import Categories, apply_category
from locations.json_blob_spider import JSONBlobSpider

BOUTIQUE_TYPES = {"BOUTIQUE FAGUO", "BOUTIQUE"}
COUNTRIES = {
    "france": "FR",
    "belgique": "BE",
}


class FaguoFRBESpider(JSONBlobSpider):
    name = "faguo_fr_be"
    item_attributes = {"brand": "Faguo", "brand_wikidata": "Q48752850"}
    locations_key = ["stores", "features"]
    start_urls = ["https://rh7jyq-z0.myshopify.com/apps/storeloc/api/getStores"]

    def extract_json(self, response):
        features = super().extract_json(response)
        # Resellers (REVENDEUR/MULTIMARQUE) are excluded: they are not all clothing
        # shops (shoe, sport, department-store corners...) and are hard to categorize
        return [
            f
            for f in features
            if f["properties"].get("active") is True and (f["properties"].get("type") or "").upper() in BOUTIQUE_TYPES
        ]

    def pre_process_data(self, feature: dict) -> None:
        feature.update(feature.pop("properties"))
        feature["name"] = feature.pop("nom")
        feature["street_address"] = feature.pop("adresse")
        feature["city"] = feature.pop("ville")
        feature["postcode"] = feature.pop("code_postal")
        if country := COUNTRIES.get((feature.pop("pays") or "").strip().lower()):
            feature["country"] = country
        # Drop null-island or out-of-range coordinates so reverse geocoding does not misfire
        coords = feature["geometry"]["coordinates"]
        if coords == [0, 0] or not (-180 <= coords[0] <= 180 and -90 <= coords[1] <= 90):
            feature.pop("geometry")

    def post_process_item(self, item, response, feature):
        apply_category(Categories.SHOP_CLOTHES, item)
        item["website"] = "https://www.faguo-store.com/pages/boutiques/" + feature["handle"]
        yield item
