from typing import AsyncIterator

from scrapy import Spider
from scrapy.http import FormRequest

from locations.categories import Categories, apply_category
from locations.hours import DAYS_FR, OpeningHours, sanitise_day
from locations.items import Feature
from locations.pipelines.address_clean_up import merge_address_lines


class BocageFRSpider(Spider):
    name = "bocage_fr"
    item_attributes = {"brand": "Bocage", "brand_wikidata": "Q104599699"}

    async def start(self) -> AsyncIterator[FormRequest]:
        yield FormRequest(
            "https://www.bocage.fr/store_locator/location/searchLocations?current_page=cms_page_view",
            formdata={"autocomplete[radius]": "all"},
            headers={"X-Requested-With": "XMLHttpRequest"},
        )

    def parse(self, response):
        for store in response.xpath('//div[@class="mw-sl__stores__list__item_block"]'):
            item = Feature()
            name = store.xpath('normalize-space(.//div[@class="mw-sl__store__info__name"])').get()
            if "ESHOP" in name:
                continue
            location = store.xpath('.//div[@class="mv-distance-info"]')
            # The Casablanca and Martinique franchises carry the head office's coordinates, swapped
            if float(location.xpath("@data-lat").get()) < 0:
                continue
            item["ref"] = location.xpath("@data-code").get()
            item["lat"] = location.xpath("@data-lat").get()
            item["lon"] = location.xpath("@data-lng").get()
            item["branch"] = name.removeprefix("BOCAGE").strip() or None
            item["addr_full"] = merge_address_lines(store.xpath(".//address/text()").getall())
            item["phone"] = store.xpath('.//div[@class="mw-sl__stores__details__tel"]/a/@href').get()
            item["website"] = store.xpath('.//div[@class="mw-location-page-link"]/a/@href').get()

            item["opening_hours"] = OpeningHours()
            for row in store.xpath(".//table/tr[th]"):
                day = sanitise_day(row.xpath("th/text()").get(), DAYS_FR)
                times = row.xpath("normalize-space(td)").get()
                if times == "Fermé":
                    item["opening_hours"].set_closed(day)
                # Stores without published hours show 01:00 - 01:00 every day
                elif times != "01:00 - 01:00":
                    for time_range in times.split(", "):
                        item["opening_hours"].add_range(day, *time_range.split(" - "))
            apply_category(Categories.SHOP_SHOES, item)
            yield item
