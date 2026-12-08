from typing import Iterable

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.pipelines.address_clean_up import merge_address_lines


class IslandsRestaurantsUSSpider(Spider):
    name = "islands_restaurants_us"
    item_attributes = {"brand": "Islands", "brand_wikidata": "Q6083699"}
    allowed_domains = ["www.islandsrestaurants.com"]
    start_urls = ["https://www.islandsrestaurants.com/locations/"]

    def parse(self, response: Response) -> Iterable[Feature]:
        for restaurant in response.xpath('//*[@class="ilm-location-list"]/li'):
            item = Feature()
            item["branch"] = restaurant.xpath(".//@data-title").get()
            item["lat"] = restaurant.xpath(".//@data-lat").get()
            item["lon"] = restaurant.xpath(".//@data-lng").get()
            item["ref"] = restaurant.xpath(".//@data-id").get()
            item["addr_full"] = merge_address_lines(
                restaurant.xpath('.//*[@class="ilm-card-address ilm-new-tab"]').xpath("normalize-space()").getall()
            )
            item["website"] = restaurant.xpath(".//a/@href").get()
            item["phone"] = restaurant.xpath('.//*[@class="ilm-card-phone"]/text()').get()
            apply_category(Categories.RESTAURANT, item)
            yield item
