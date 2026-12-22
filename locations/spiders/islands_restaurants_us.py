from typing import Iterable

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.items import Feature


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
            item["street_address"], locality = restaurant.css(".ilm-card-address::text").getall()
            item["city"], region = locality.rsplit(", ", 1)
            item["state"], item["postcode"] = region.split()
            item["website"] = restaurant.xpath(".//a/@href").get()
            item["phone"] = restaurant.xpath('.//*[@class="ilm-card-phone"]/text()').get()
            apply_category(Categories.RESTAURANT, item)
            yield item
