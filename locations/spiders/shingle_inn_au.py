from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import DAYS_EN
from locations.items import Feature, set_closed
from locations.storefinders.wp_store_locator import WPStoreLocatorSpider


class ShingleInnAUSpider(WPStoreLocatorSpider):
    name = "shingle_inn_au"
    item_attributes = {"brand": "Shingle Inn", "brand_wikidata": "Q7497463"}
    start_urls = [
        "https://www.shingleinn.com/wp-admin/admin-ajax.php?action=store_search&lat=-27.4704528&lng=153.0260341&max_results=500&search_radius=5000&autoload=1"
    ]
    days = DAYS_EN

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        if item["name"].startswith("Shingle Inn"):
            item["branch"] = item.pop("name").removeprefix("Shingle Inn").strip()
            if item["branch"].endswith("(Temporarily Closed)"):
                item["branch"] = item["branch"].removesuffix("(Temporarily Closed)").strip()
                set_closed(item)
        apply_category(Categories.RESTAURANT, item)
        yield item
