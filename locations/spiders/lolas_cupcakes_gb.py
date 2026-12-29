from scrapy import Spider

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours
from locations.items import Feature
from locations.pipelines.address_clean_up import clean_address


class LolasCupcakesGBSpider(Spider):
    name = "lolas_cupcakes_gb"
    item_attributes = {"brand": "Lola's Cupcakes", "brand_wikidata": "Q114853535", "name": "Lola's Cupcakes"}
    start_urls = ["https://www.lolas.co.uk/pages/stores"]

    def parse(self, response):
        for location in response.xpath('//div[contains(@class, "sidebar-location ")]'):
            item = Feature()
            item["website"] = item["ref"] = response.urljoin(
                location.xpath('.//a[starts-with(@href, "/pages/store-location/")]/@href').get()
            )
            item["branch"] = location.xpath("@data-name").get().removesuffix(" Locker").removesuffix(" Collection")
            item["lat"] = location.xpath("@data-latitude").get()
            item["lon"] = location.xpath("@data-longitude").get()
            item["addr_full"] = clean_address(location.xpath('.//p[@class="address"]/text()').get())
            item["image"] = response.urljoin(location.xpath('.//img[@class="thumbnail"]/@src').get())

            item["opening_hours"] = OpeningHours()
            for day in location.xpath('.//div[@class="day-container"]'):
                item["opening_hours"].add_ranges_from_string(" ".join(day.xpath("span/text()").getall()))

            if location.xpath('.//div[@class="store-type"]/@data-type').get() == "Locker":
                # Collection lockers for orders placed online
                apply_category(Categories.PARCEL_LOCKER, item)
            else:
                apply_category(Categories.SHOP_PASTRY, item)
            yield item
