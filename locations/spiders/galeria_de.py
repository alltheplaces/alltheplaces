from locations.storefinders.uberall import UberallSpider


class GaleriaDESpider(UberallSpider):
    name = "galeria_de"
    item_attributes = {"brand": "Galeria", "brand_wikidata": "Q80220059"}
    key = "yQ7AVSxcAEpMdcx1mMWkSEwH8SenmY"

    def post_process_item(self, item, response, location):
        item["branch"] = item.pop("name").removeprefix("GALERIA ")
        yield item
