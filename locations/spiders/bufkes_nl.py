from locations.storefinders.agile_store_locator import AgileStoreLocatorSpider


class BufkesNLSpider(AgileStoreLocatorSpider):
    name = "bufkes_nl"
    item_attributes = {"brand": "Bufkes", "brand_wikidata": "Q124348748"}
    allowed_domains = ["bufkes.nl"]

    def post_process_item(self, item, response, feature):
        item["branch"] = item.pop("name").removeprefix("Bufkes ")
        yield item
