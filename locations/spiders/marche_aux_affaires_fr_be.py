from locations.categories import Categories, apply_category
from locations.json_blob_spider import JSONBlobSpider


class MarcheAuxAffairesFRBESpider(JSONBlobSpider):
    name = "marche_aux_affaires_fr_be"
    start_urls = ["https://marcheauxaffaires.fr/carte/magasins.php"]

    def post_process_item(self, item, response, feature):
        item["ref"] = str(feature["id_store"])
        brand = feature["name"]
        item["name"] = f"{feature['city'].strip()} - {brand}" if brand else feature["city"].strip()
        country = {"France": "FR", "Belgium": "BE", "Guadeloupe": "FR"}.get(feature.get("country"))
        item["country"] = country or ("FR" if len(feature["postcode"]) == 5 else "BE")
        if not brand or "MARCH" in brand.upper():
            item["brand"] = "Marché aux Affaires"
            item["brand_wikidata"] = "Q105030094"
            apply_category(Categories.SHOP_VARIETY_STORE, item)
        else:
            item["operator"] = brand
        yield item
