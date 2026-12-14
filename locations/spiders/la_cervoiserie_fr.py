import re

from scrapy.spiders import SitemapSpider

from locations.hours import DAYS_FR, OpeningHours
from locations.items import Feature
from locations.pipelines.address_clean_up import merge_address_lines


class LaCervoiserieFRSpider(SitemapSpider):
    name = "la_cervoiserie_fr"
    item_attributes = {"brand": "La Cervoiserie", "brand_wikidata": "Q101788539"}
    sitemap_urls = ["https://www.lacervoiserie.com/page-sitemap.xml"]
    sitemap_rules = [(r"/(la-)?cervoiserie-[^/]+-cave-et-bar-a-biere(-\d+)?/$", "parse")]

    def parse(self, response):
        item = Feature()
        item["ref"] = item["website"] = response.url
        item["branch"] = re.sub(
            r"^La Cervoiserie\s+|\s*-\s*cave.*$", "", response.xpath("//title/text()").get(), flags=re.IGNORECASE
        ).strip()

        item["addr_full"] = merge_address_lines(response.css(".elementor-element-42a0963 p ::text").getall())

        item["phone"] = response.xpath('//a[starts-with(@href, "tel:")]/@href').get()
        item["email"] = response.xpath('//a[starts-with(@href, "mailto:")]/@href').get()

        oh = OpeningHours()
        for line in response.xpath("//p[strong]"):
            day = DAYS_FR.get(line.xpath("normalize-space(strong)").get().title())
            if not day:
                continue
            times = line.xpath("normalize-space(.)").get()
            ranges = re.findall(r"(\d{1,2})H(\d{2})?\s*[–-]\s*(\d{1,2})H(\d{2})?", times, flags=re.IGNORECASE)
            if not ranges and "FERMÉ" in times.upper():
                oh.set_closed(day)
            for open_h, open_m, close_h, close_m in ranges:
                oh.add_range(day, f"{open_h}:{open_m or '00'}", f"{close_h}:{close_m or '00'}")
        item["opening_hours"] = oh

        yield item
