from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.location_bank import LocationBankSpider


class LocationBankCompanySpider(LocationBankSpider):
    name = "location_bank_company"
    client_id = "8dca5bbb-f571-46d5-a65b-cdd5cc6d4953"
    item_attributes = {"brand": "Location Bank", "brand_wikidata": "Q129264350"}

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        apply_category(Categories.OFFICE_COMPANY, item)
        yield item
