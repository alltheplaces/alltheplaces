import re

from scrapy.http import Response
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.hours import DAYS_FR, OpeningHours, sanitise_day
from locations.items import Feature


class CargoFRSpider(SitemapSpider):
    name = "cargo_fr"
    item_attributes = {"brand": "CarGo", "brand_wikidata": "Q117662226", "name": "CarGo"}
    sitemap_urls = ["https://www.cargo.fr/sitemap.xml"]
    sitemap_rules = [(r"/les-agences-cargo/cargo-location-de-vehicules-[^/]+(?<!-close)$", "parse")]
    requires_proxy = True  # Cloudflare

    def parse(self, response: Response):
        if not response.css("#LocationId"):
            return  # Retired agencies redirect to the booking page

        item = Feature()
        item["ref"] = response.css("#LocationId::attr(value)").get()
        item["branch"] = response.xpath("//title/text()").re_first(r"utilitaire (?:CarGo )?(.+?) \(").title()
        item["addr_full"] = response.css("span.address::text").get()
        item["phone"] = response.xpath('//div[contains(text(), "Téléphone :")]/text()').re_first(r":(.+)")
        item["lat"] = response.css(".latlong::attr(data-lat)").get()
        item["lon"] = response.css(".latlong::attr(data-long)").get()
        item["website"] = response.url

        item["opening_hours"] = OpeningHours()
        for rule in response.css("li:has(span.schedule)"):
            day = sanitise_day(rule.css("span.day::text").get(), DAYS_FR)
            schedule = rule.css("span.schedule::text").get()
            if "Fermé" in schedule:
                item["opening_hours"].set_closed(day)
            for start_time, end_time in re.findall(r"(\d\d:\d\d) - (\d\d:\d\d)", schedule):
                item["opening_hours"].add_range(day, start_time, end_time)

        apply_category(Categories.CAR_RENTAL, item)
        yield item
