import html
from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.items import Feature, SocialMedia, set_social_media
from locations.storefinders.wp_store_locator import WPStoreLocatorSpider


class KinoPLSpider(WPStoreLocatorSpider):
    name = "kino_pl"
    item_attributes = {"brand": "Kino za Rogiem", "brand_wikidata": "Q126195830"}
    start_urls = [
        "https://kinozarogiem.pl/wp-admin/admin-ajax.php?action=store_search&lat=52.205393&lng=21.038004&autoload=1"
    ]
    requires_proxy = "PL"

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        item["website"] = feature["permalink"]
        if "facebook.com" in (url := html.unescape(feature.get("url") or "")):
            set_social_media(item, SocialMedia.FACEBOOK, url)
        apply_category(Categories.CINEMA, item)
        yield item
