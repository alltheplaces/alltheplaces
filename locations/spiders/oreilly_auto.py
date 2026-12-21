import re

from scrapy.spiders import SitemapSpider

from locations.hours import OpeningHours
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider
from locations.user_agents import BROWSER_DEFAULT


class OreillyAutoSpider(
    SitemapSpider,
):
    name = "oreilly_auto"
    item_attributes = {"brand": "O'Reilly Auto Parts", "brand_wikidata": "Q7071951", "country": "US"}
    allowed_domains = ["locations.oreillyauto.com"]
    sitemap_urls = ["https://locations.oreillyauto.com/sitemap.xml"]
    sitemap_rules = [(r"autoparts-([0-9]+)\.html", "parse")]
    wanted_types = ["AutoPartsStore"]
    custom_settings = {"USER_AGENT": BROWSER_DEFAULT}  # | DEFAULT_PLAYWRIGHT_SETTINGS

    def parse(self, response):

        item = Feature()
        item["branch"] = response.xpath("//h1/text()").get().removeprefix("O'Reilly Auto Parts - ")
        item["city"] = response.xpath('//*[@name="city"]/@content').get()
        item["state"] = response.xpath('//*[@name="state"]/@content').get()
        item["postcode"] = response.xpath('//*[@name="zip"]/@content').get()
        item["addr_full"] = response.xpath('//*[@name="address"]/@content').get()
        item["ref"] = item["website"] = response.url
        item["lat"] = re.search(r"latitude\":\s*\"(\d+\.\d+)\",", response.text).group(1)
        item["lon"] = re.search(r"longitude\":\s*\"(-?\d+\.\d+)\"", response.text).group(1)
        try:
            oh = OpeningHours()
            opening_hours_text = re.search(r"openingHours\":\s*\"(.*?)\",", response.text).group(1)
            oh.add_ranges_from_string(opening_hours_text)
            item["opening_hours"] = oh
        except:
            pass
        yield item
