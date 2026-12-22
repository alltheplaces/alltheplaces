from typing import Iterable
from urllib.parse import parse_qs, urlparse

from scrapy.http import Response
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.hours import CLOSED_NL, DAYS_NL, OpeningHours
from locations.items import Feature


class BakkerVanMaanenNLSpider(SitemapSpider):
    name = "bakker_van_maanen_nl"
    item_attributes = {"brand": "Bakker van Maanen", "brand_wikidata": "Q123435188"}
    sitemap_urls = ["https://www.bakkervanmaanen.nl/robots.txt"]
    sitemap_follow = [r"locatie-sitemap\.xml"]
    sitemap_rules = [(r"/locatie/[^/]+/$", "parse")]

    def parse(self, response: Response) -> Iterable[Feature]:
        item = Feature()
        item["ref"] = urlparse(response.url).path.strip("/").split("/")[-1]
        item["branch"] = response.xpath("//h1/text()").get().strip()
        item["website"] = response.url

        info = response.xpath('//ul[li/i[contains(@class, "fa-map-marker-alt")]]')
        item["street_address"] = info.xpath('./li[i[contains(@class, "fa-map-marker-alt")]]/text()').get().strip()
        postcode_city = info.xpath('./li[i[contains(@class, "fa-empty")]]/text()').get().split()
        if len(postcode_city[1]) == 2:
            item["postcode"] = " ".join(postcode_city[:2])
            item["city"] = " ".join(postcode_city[2:])
        else:
            item["postcode"] = postcode_city[0]
            item["city"] = " ".join(postcode_city[1:])
        item["phone"] = info.xpath('.//a[starts-with(@href, "tel:")]/@href').get().removeprefix("tel:")

        coords = parse_qs(
            urlparse(response.xpath('//iframe[contains(@src, "maps.google.com/maps")]/@src').get()).query
        )["q"][0]
        item["lat"], item["lon"] = coords.split(",")

        oh = OpeningHours()
        for row in response.xpath("//table//tr"):
            oh.add_ranges_from_string(" ".join(row.xpath("./td//text()").getall()), days=DAYS_NL, closed=CLOSED_NL)
        item["opening_hours"] = oh

        apply_category(Categories.SHOP_BAKERY, item)
        yield item
