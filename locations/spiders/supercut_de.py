from locations.storefinders.klier_hair_group import KlierHairGroupSpider


class SupercutDESpider(KlierHairGroupSpider):
    name = "supercut_de"
    start_urls = ["https://supercut-friseur.de/salonfinder/"]
    item_attributes = {"brand": "Super Cut", "brand_wikidata": "Q64139077"}

    def post_process_item(self, item, response, feature):
        item["branch"] = item.pop("name").removeprefix("Super Cut ")
        yield from super().post_process_item(item, response, feature)
