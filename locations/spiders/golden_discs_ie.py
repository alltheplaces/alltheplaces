from locations.storefinders.storemapper import StoremapperSpider


class GoldenDiscsIESpider(StoremapperSpider):
    name = "golden_discs_ie"
    item_attributes = {"brand": "Golden Discs", "brand_wikidata": "Q5579324"}
    company_id = "4298"

    def parse_item(self, item, location):
        item["branch"] = item.pop("name").removeprefix("Golden Discs (").removesuffix(")")
        yield item
