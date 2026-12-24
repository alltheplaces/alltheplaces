from locations.storefinders.stockist import StockistSpider


class GodivaChocolatierAUSpider(StockistSpider):
    name = "godiva_chocolatier_au"
    item_attributes = {"brand": "Godiva", "brand_wikidata": "Q931084"}
    key = "u17509"

    def parse_item(self, item, location):
        item["branch"] = item.pop("name").removeprefix("Godiva ")
        yield item
