import re

from locations.categories import Categories, apply_category
from locations.storefinders.stat import StatSpider


class ParisBaguetteCASpider(StatSpider):
    name = "paris_baguette_ca"
    item_attributes = {"brand": "Paris Baguette", "brand_wikidata": "Q62605260"}
    start_urls = ["https://parisbaguette.ca/stat/api/locations/search?limit=20000&fields=displayname_displaynameline1"]

    def post_process_item(self, item, response, store):
        if match := re.search(r"\((\d+C)\)", item["ref"]):
            item["ref"] = match.group(1)
        item["branch"] = store["displayFields"]["displayname_displaynameline1"]
        apply_category(Categories.SHOP_BAKERY, item)
        yield item
