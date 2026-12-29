from locations.storefinders.klier_hair_group import KlierHairGroupSpider


class HairExpressDESpider(KlierHairGroupSpider):
    name = "hair_express_de"
    start_urls = ["https://www.hairexpress-friseur.de/salons/"]
    item_attributes = {"brand": "Hair Express", "brand_wikidata": "Q57550814"}

    def post_process_item(self, item, response, feature):
        item["branch"] = item.pop("name").removeprefix("HairExpress ")
        yield from super().post_process_item(item, response, feature)
