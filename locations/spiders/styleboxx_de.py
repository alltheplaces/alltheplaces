from locations.storefinders.klier_hair_group import KlierHairGroupSpider


class StyleboxxDESpider(KlierHairGroupSpider):
    name = "styleboxx_de"
    start_urls = ["https://www.styleboxx-klier.de/salons/"]
    item_attributes = {"brand": "Styleboxx", "brand_wikidata": "Q121888237"}

    def post_process_item(self, item, response, feature):
        item["branch"] = item.pop("name").removeprefix("styleboxx ")
        yield from super().post_process_item(item, response, feature)
