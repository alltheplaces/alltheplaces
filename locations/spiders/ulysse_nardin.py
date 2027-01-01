from locations.storefinders.sowind import SowindSpider


class UlysseNardinSpider(SowindSpider):
    name = "ulysse_nardin"
    item_attributes = {"brand": "Ulysse Nardin", "brand_wikidata": "Q690001", "name": "Ulysse Nardin"}
    start_urls = ["https://www.ulysse-nardin.com/boutiques"]
