from typing import Iterable

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.amazon_locker import AmazonLockerSpider


class AmazonLockerFRSpider(AmazonLockerSpider):
    # Countries removed for having no lockers: LU, MC
    name = "amazon_locker_fr"
    allowed_domains = ["www.amazon.fr"]

    def parse_item(self, item: Feature, feature: dict) -> Iterable[Feature]:
        apply_category(Categories.PARCEL_LOCKER, item)
        yield item
