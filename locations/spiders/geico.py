from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.google_url import extract_google_position
from locations.hours import OpeningHours
from locations.items import Feature

MAP_URL = "https://www.geico.com/public/php/geo_map.php?"


class GeicoSpider(SitemapSpider):
    name = "geico"
    item_attributes = {"brand": "GEICO", "brand_wikidata": "Q1498689"}
    allowed_domains = ["www.geico.com"]
    sitemap_urls = ["https://www.geico.com/sitemap.xml"]
    sitemap_rules = [(r"https://www.geico.com/insurance-agents/[^/]+/[^/]+/[^/]+/", "parse")]

    def parse(self, response: TextResponse):
        item = Feature()
        item["name"] = self.item_attributes["brand"]
        item["addr_full"] = response.xpath('//*[@class="gea-page_officeAddress__8XZBY"]//text()').get()
        item["phone"] = response.xpath('//*[contains(@href,"tel:")]/text()').get()
        item["email"] = response.xpath('//*[contains(@href,"mailto:")]/text()').get()
        item["ref"] = item["website"] = response.url
        extract_google_position(item, response)
        try:
            oh = OpeningHours()
            for day_time in response.xpath('//*[@class="gea-page_officeHours__UZ_6a"]/p'):
                oh.add_ranges_from_string(day_time.xpath("./text()").get())
            item["opening_hours"] = oh
        except:
            pass
        apply_category(Categories.OFFICE_INSURANCE, item)
        yield item
