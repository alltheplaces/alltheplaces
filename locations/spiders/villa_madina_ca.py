from locations.storefinders.super_store_finder import SuperStoreFinderSpider


class VillaMadinaCASpider(SuperStoreFinderSpider):
    name = "villa_madina_ca"
    item_attributes = {"brand": "Villa Madina", "brand_wikidata": "Q64876884"}
    allowed_domains = ["villamadina.com"]

    def parse_item(self, item, location):
        item["branch"] = item.pop("name")
        yield item
