from typing import Iterable

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.rio_seo import RioSeoSpider


class ClairesSpider(RioSeoSpider):
    name = "claires"
    item_attributes = {"brand_wikidata": "Q2974996"}
    end_point = "https://maps.stores.claires.com"

    def post_process_feature(self, feature: Feature, location: dict) -> Iterable[Feature]:
        feature["branch"] = feature.pop("name")
        apply_category(Categories.SHOP_FASHION_ACCESSORIES, feature)
        yield feature
