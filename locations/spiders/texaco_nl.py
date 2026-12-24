import re

from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.hours import DAYS, DAYS_3_LETTERS, OpeningHours
from locations.items import Feature
from locations.pipelines.address_clean_up import merge_address_lines


class TexacoNLSpider(SitemapSpider):
    name = "texaco_nl"
    item_attributes = {"brand": "Texaco", "brand_wikidata": "Q775060"}
    sitemap_urls = ["https://texaco.nl/locations-sitemap.xml"]

    def parse(self, response):
        item = Feature()
        item["website"] = item["ref"] = response.url
        item["name"] = response.xpath("//title/text()").get()
        addr = response.xpath('//section[@class="locationDetail noHero"]//p/text()').getall()
        item["street_address"] = addr[0]
        item["addr_full"] = merge_address_lines(addr)
        item["phone"] = response.xpath('//section[@class="locationDetail noHero"]//a/text()').get()
        oh = OpeningHours()
        for k, v in zip(DAYS_3_LETTERS, DAYS):
            # A day can have several ranges, e.g. "6:30 - 12.30 - 14:00 - 18:00"
            times = response.xpath(f'//*[@id="{k.lower()}"]/text()').get()
            for start, end in re.findall(r"(\d+[:.]\d\d)\s*-\s*(\d+[:.]\d\d)", times):
                oh.add_range(v, start.replace(".", ":"), end.replace(".", ":"))
        item["opening_hours"] = oh
        # Stations without coordinates have "setView([, ]"
        if coords := re.search(r"setView\(\[([\d.]+), ([\d.]+)\]", response.text):
            item["lat"], item["lon"] = coords.groups()
        apply_category(Categories.FUEL_STATION, item)
        yield item
