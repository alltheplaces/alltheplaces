from locations.storefinders.klier_hair_group import KlierHairGroupSpider


class KlierDESpider(KlierHairGroupSpider):
    name = "klier_de"
    start_urls = ["https://www.klier.de/salons/"]
    item_attributes = {"brand": "Klier", "brand_wikidata": "Q121888036"}

    def post_process_item(self, item, response, feature):
        item["branch"] = item.pop("name").removeprefix("KLIER ")
        yield from super().post_process_item(item, response, feature)
