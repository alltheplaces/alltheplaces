from locations.storefinders.stockist import StockistSpider


class WallaceBishopAUSpider(StockistSpider):
    name = "wallace_bishop_au"
    item_attributes = {
        "brand_wikidata": "Q18636699",
        "brand": "Wallace Bishop",
    }
    key = "u8410"

    def parse_item(self, item, location):
        item["branch"] = item.pop("name").removeprefix("Wallace Bishop ")
        for field in location["custom_fields"]:
            if field["id"] == 2971:  # Directions & Store Details
                item["website"] = field["value"]
        yield item
