from locations.storefinders.uberall import UberallSpider


class GrapeTreeGBSpider(UberallSpider):
    name = "grape_tree_gb"
    item_attributes = {"brand": "Grape Tree", "brand_wikidata": "Q87071497"}
    key = "N2WuycvqRWwy4Hd0bYpVzqN7jllSkA"

    def post_process_item(self, item, response, location):
        item["branch"] = item.pop("name").removeprefix("Grape Tree ")
        yield item
