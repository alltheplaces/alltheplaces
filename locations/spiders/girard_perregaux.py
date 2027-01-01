from locations.storefinders.sowind import SowindSpider


class GirardPerregauxSpider(SowindSpider):
    name = "girard_perregaux"
    item_attributes = {"brand": "Girard-Perregaux", "brand_wikidata": "Q676416", "name": "Girard-Perregaux"}
    start_urls = ["https://www.girard-perregaux.com/stores"]
