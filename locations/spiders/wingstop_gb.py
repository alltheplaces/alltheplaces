from locations.storefinders.nomnom import NomNomSpider


class WingstopGBSpider(NomNomSpider):
    name = "wingstop_gb"
    item_attributes = {"brand": "Wingstop", "brand_wikidata": "Q8025339"}
    start_urls = ["https://www.wingstop.co.uk/api/stores"]

    def post_process_item(self, item, response, feature):
        if not item.get("branch"):
            item["branch"] = item.pop("name").removeprefix("Wingstop ")
        yield item
