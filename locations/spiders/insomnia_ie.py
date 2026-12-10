import re

from scrapy.http import Response
from scrapy.spiders import SitemapSpider

from locations.categories import Extras, apply_yes_no
from locations.hours import OpeningHours
from locations.items import Feature


class InsomniaIESpider(SitemapSpider):
    name = "insomnia_ie"
    item_attributes = {"brand": "Insomnia", "brand_wikidata": "Q6038271"}
    sitemap_urls = ["https://www.insomnia.ie/sitemap.xml"]
    sitemap_rules = [("/nearest-coffee-shop/store/", "parse")]

    def parse(self, response: Response, **kwargs):
        item = Feature()
        item["ref"] = item["website"] = response.url
        item["branch"] = response.xpath('//div[@class="location-title"]/h1/text()').get()
        item["addr_full"] = response.xpath('//div[@class="location-title"]/p/text()').get()
        item["phone"] = response.xpath('//div[@class="location-title"]/p/a[starts-with(@href, "tel:")]/text()').get()
        item["lat"], item["lon"] = re.search(
            r"storePosition = { lat: (-?[\d.]+), lng: (-?[\d.]+) }", response.text
        ).groups()

        # "Sun/BH" covers Sundays and bank holidays.
        hours = response.xpath('normalize-space(//div[@class="location-hours"]/text()[last()])').get()
        item["opening_hours"] = OpeningHours()
        item["opening_hours"].add_ranges_from_string(hours.replace("Sun/BH", "Sun"))

        facilities = [li.strip() for li in response.xpath('//div[@class="location-facilities"]//li/text()').getall()]
        apply_yes_no(Extras.WIFI, item, "Wifi Available" in facilities)
        apply_yes_no(Extras.WHEELCHAIR, item, "Wheelchair Accessible" in facilities)

        yield item
