from locations.categories import Categories, apply_category
from locations.storefinders.go_review import GoReviewSpider


class HudsonsZASpider(GoReviewSpider):
    name = "hudsons_za"
    item_attributes = {"brand": "Hudsons", "brand_wikidata": "Q130400275"}
    start_urls = ["https://hudsons.goreview.co.za/"]

    def post_process_item(self, item, response):
        item["branch"] = item["branch"].replace("Hudsons ", "")
        item["name"] = self.item_attributes["brand"]
        apply_category(Categories.RESTAURANT, item)
        yield item
