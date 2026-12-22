from locations.categories import Categories, apply_category
from locations.json_blob_spider import JSONBlobSpider


class BigFernandSpider(JSONBlobSpider):
    name = "big_fernand"
    item_attributes = {
        "brand": "Big Fernand",
        "brand_wikidata": "Q19521346",
    }
    start_urls = ["https://restaurants.bigfernand.com/wp-content/uploads/ssf-wp-uploads/ssf-data.json"]
    name_is_branch = True
    locations_key = "item"

    def pre_process_data(self, location):
        location["name"] = location.pop("location").removeprefix("Big Fernand ")
        location["website"] = location.pop("exturl")
        # Let the country pipeline resolve overseas territories from coordinates.
        location.pop("country")

    def post_process_item(self, item, response, location):
        apply_category(Categories.FAST_FOOD, item)
        yield item
