from typing import Any, AsyncIterator

from scrapy import Request, Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours
from locations.items import Feature


class AfgriEquipmentBWNAZAZWSpider(Spider):
    name = "afgri_equipment_bw_na_za_zw"
    item_attributes = {"brand": "AFGRI Equipment", "brand_wikidata": "Q119264464"}
    allowed_domains = ["www.afgriequipment.co.za"]

    async def start(self) -> AsyncIterator[Request]:
        yield Request("https://www.afgriequipment.co.za/dealer-locator")

    def parse(self, response: Response, **kwargs: Any) -> Any:
        for location in response.xpath('//*[@id="store-list"]/*[@data-lat]'):
            item = Feature()
            item["ref"] = location.xpath("@data-id").get()
            item["lat"] = location.xpath("@data-lat").get()
            item["lon"] = location.xpath("@data-lng").get()
            item["branch"] = location.xpath("@data-title").get().replace(self.item_attributes["brand"], "").strip()
            address = location.xpath(
                './/*[@class="dealer-locations-list-item-address"]/*[contains(@class, "address-component")]/text()'
            ).getall()
            item["street_address"] = address[0]
            item["city"] = address[1]
            if len(address) > 2:
                item["postcode"] = address[2]
            item["phone"] = location.xpath('.//a[starts-with(@href, "tel:")]/@href').get("").removeprefix("tel:")
            item["email"] = location.xpath('.//a[starts-with(@href, "mailto:")]/@href').get("").removeprefix("mailto:")
            item["opening_hours"] = OpeningHours()
            try:
                item["opening_hours"].add_ranges_from_string(
                    location.xpath('.//*[@class="dealer-open-hours"]/text()').get()
                )
            except Exception:
                pass
            apply_category(Categories.SHOP_AGRARIAN, item)
            yield item
