from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours
from locations.items import Feature


class ChevysUSSpider(SitemapSpider):
    name = "chevys_us"
    item_attributes = {"brand": "Chevys Fresh Mex", "brand_wikidata": "Q5094466"}
    sitemap_urls = ["https://www.chevys.com/robots.txt"]
    sitemap_follow = [r"locations-sitemap\.xml$"]
    sitemap_rules = [(r"/location/[^/]+/$", "parse")]

    def parse(self, response):
        item = Feature()
        item["ref"] = response.url.rstrip("/").split("/")[-1]
        item["branch"] = response.xpath("//div[@class='location-header']//h1/text()").get()
        item["lat"] = response.xpath("//div[@class='marker']/@data-lat").get()
        item["lon"] = response.xpath("//div[@class='marker']/@data-lng").get()
        address = response.xpath("//a[@class='address']//text()").getall()
        item["street_address"] = address[0]
        item["city"], item["state"] = address[1].split(", ")
        item["phone"] = response.xpath("//a[starts-with(@href, 'tel:')]/text()").get()
        item["website"] = response.url

        oh = OpeningHours()
        for row in response.xpath("//div[@class='hours--detail']"):
            day = row.xpath("./p[@class='day']/text()").get()
            hours = row.xpath("./p[@class='hours']/text()").get()
            if "Closed" in hours:
                oh.set_closed(day)
            else:
                open_time, close_time = hours.split(" to ")
                oh.add_range(day, open_time, close_time, time_format="%I:%M %p")
        item["opening_hours"] = oh

        apply_category(Categories.RESTAURANT, item)
        yield item
