from typing import Iterable
from urllib.parse import parse_qs, urlparse

from scrapy.http import Response
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.hours import DAYS_NL, OpeningHours, sanitise_day
from locations.items import Feature


class BagelsBeansNLSpider(SitemapSpider):
    name = "bagels_beans_nl"
    item_attributes = {"brand": "Bagels & Beans", "brand_wikidata": "Q13433690"}
    sitemap_urls = ["https://www.bagelsbeans.nl/robots.txt"]
    sitemap_follow = [r"vestiging-sitemap\.xml"]
    sitemap_rules = [(r"/vestigingen/[^/]+/$", "parse")]
    custom_settings = {"CONCURRENT_REQUESTS_PER_DOMAIN": 1}

    def parse(self, response: Response) -> Iterable[Feature]:
        item = Feature()
        item["ref"] = urlparse(response.url).path.strip("/").split("/")[-1]
        item["branch"] = response.xpath("//h1/text()").get().strip()
        item["website"] = response.url

        description = response.xpath('//meta[@name="description"]/@content').get()
        street, _, rest = description.split("•")[0].partition(",")
        item["street_address"] = street.strip()
        parts = rest.split()
        if len(parts[1]) == 2:
            item["postcode"] = " ".join(parts[:2])
            item["city"] = " ".join(parts[2:])
        else:
            item["postcode"] = parts[0]
            item["city"] = " ".join(parts[1:])

        item["phone"] = response.xpath('//a[starts-with(@href, "tel:")]/text()').get()
        if email := response.xpath('//a[starts-with(@href, "mailto:")]/@href').get():
            item["email"] = email.removeprefix("mailto:")

        place_url = response.xpath('//address//a[contains(@href, "place_id")]/@href').get()
        item["extras"]["ref:google:place_id"] = parse_qs(urlparse(place_url).query)["q"][0].removeprefix("place_id:")

        map_url = response.xpath('//img[contains(@src, "serve_google_static_map")]/@src').get()
        coords = parse_qs(urlparse(map_url).query)
        item["lat"] = coords["lat"][0]
        item["lon"] = coords["lng"][0]

        oh = OpeningHours()
        for row in response.xpath("//table//tr"):
            day = sanitise_day(row.xpath("./th/text()").get("").strip(), DAYS_NL)
            hours = row.xpath("./td/text()").get("").strip()
            if not day:
                continue
            if hours == "Gesloten":
                oh.set_closed(day)
            else:
                open_time, close_time = hours.split(" - ")
                oh.add_range(day, open_time, close_time, time_format="%H:%M")
        item["opening_hours"] = oh

        apply_category(Categories.COFFEE_SHOP, item)
        yield item
