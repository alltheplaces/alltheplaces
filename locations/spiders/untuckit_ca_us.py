from locations.storefinders.storemapper import StoremapperSpider


class UntuckitCAUSSpider(StoremapperSpider):
    name = "untuckit_ca_us"
    item_attributes = {
        "brand_wikidata": "Q28207006",
        "brand": "UNTUCKit",
    }
    company_id = "5048"

    def parse_item(self, item, location):
        item["branch"] = item.pop("name")
        yield item
