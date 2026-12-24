from locations.categories import Categories, apply_category
from locations.storefinders.uberall import UberallSpider


class SpaceNkGBSpider(UberallSpider):
    name = "space_nk_gb"
    item_attributes = {
        "brand_wikidata": "Q7572184",
        "brand": "Space NK",
    }
    key = "bdwTQJoL7hB55B0EimfSmXjiMRV8eg"

    def post_process_item(self, item, response, location):
        apply_category(Categories.SHOP_COSMETICS, item)
        yield item
