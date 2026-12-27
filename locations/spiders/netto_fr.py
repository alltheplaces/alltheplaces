from locations.storefinders.uberall import UberallSpider


class NettoFRSpider(UberallSpider):
    name = "netto_fr"
    item_attributes = {"brand": "Netto", "brand_wikidata": "Q2720988"}
    key = "OWc3zgl9ql555j9wvYm0ecrD94vaeK"

    def post_process_item(self, item, response, location):
        item["branch"] = item.pop("name").removeprefix("Netto ").removeprefix("NETTO ")
        yield item
