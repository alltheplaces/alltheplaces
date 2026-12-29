from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.google_url import url_to_coords
from locations.hours import OpeningHours
from locations.items import Feature


class SquiresLoftAUSpider(SitemapSpider):
    name = "squires_loft_au"
    item_attributes = {"name": "Squires Loft", "brand": "Squires Loft", "brand_wikidata": "Q141237587"}
    sitemap_urls = ["https://squiresloft.com.au/our-locations-sitemap.xml"]
    sitemap_rules = [(r"/our-locations/[^/]+/$", "parse")]

    def parse(self, response):
        item = Feature()
        item["ref"] = item["website"] = response.url
        item["branch"] = response.xpath('//div[@class="stitle"]/h5/text()').get().removeprefix("SQUIRES LOFT ").title()
        item["addr_full"] = response.xpath('//div[contains(@class, "loc_add")]//a/text()').get()
        item["phone"] = response.xpath('//div[contains(@class, "lcon_num")]//a/text()').get()
        item["email"] = response.xpath('//div[contains(@class, "lemail_add")]//a/text()').get()
        item["lat"], item["lon"] = url_to_coords(
            response.xpath('//iframe[contains(@data-src, "maps/embed")]/@data-src').get()
        )

        hours = " ".join(response.xpath('//div[contains(@class, "timeslot")]//text()').getall())
        # Some stores close "Late", with no closing time
        if "late" not in hours.lower():
            item["opening_hours"] = OpeningHours()
            item["opening_hours"].add_ranges_from_string(hours.replace("&", ","))

        apply_category(Categories.RESTAURANT, item)
        item["extras"]["cuisine"] = "steak"
        yield item
