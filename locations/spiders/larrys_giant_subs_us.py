from scrapy import Spider
from scrapy.http import HtmlResponse

from locations.categories import Categories, apply_category
from locations.items import Feature


class LarrysGiantSubsUSSpider(Spider):
    name = "larrys_giant_subs_us"
    item_attributes = {"brand": "Larry's Giant Subs", "brand_wikidata": "Q6489839"}
    start_urls = ["https://larryssubs.com/find"]

    def parse(self, response: HtmlResponse):
        for location in response.css("div.location"):
            item = Feature()
            item["ref"] = location.css("h6::text").get().removeprefix("Restaurant #")
            item["lat"] = location.attrib["data-lat"]
            item["lon"] = location.attrib["data-lon"]

            address = location.css("h5")[0].css("::text").getall()
            item["street_address"] = address[0]
            city, state_postcode = address[1].split(", ")
            item["city"] = city
            item["state"], item["postcode"] = state_postcode.split()

            item["phone"] = location.xpath('.//h5[contains(., "Phone:")]/text()').get()

            apply_category(Categories.FAST_FOOD, item)

            yield item
