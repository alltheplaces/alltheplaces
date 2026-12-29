from typing import Any, Iterable

from scrapy.http import Response
from scrapy.spiders import SitemapSpider

from locations.categories import Extras, apply_yes_no
from locations.google_url import extract_google_position
from locations.hours import OpeningHours
from locations.items import Feature


def decode_email(s):
    s = bytes.fromhex(s)
    return "".join(chr(c ^ s[0]) for c in s[1:])


class ChiquitoGBSpider(SitemapSpider):
    name = "chiquito_gb"
    item_attributes = {"brand": "Chiquito", "brand_wikidata": "Q5101775"}
    sitemap_urls = ["https://www.chiquito.co.uk/sitemap.xml"]
    sitemap_rules = [(r"/restaurants/[-\w]+", "parse")]

    def parse(self, response: Response, **kwargs: Any) -> Any:
        item = Feature()
        extract_google_position(item, response)
        item["ref"] = item["website"] = response.url
        item["addr_full"] = response.xpath('//*[@class="address"]/text()').get()
        item["phone"] = response.xpath('//*[contains(@href, "tel:")]/@href').get()
        item["email"] = decode_email(response.xpath("//@data-cfemail").get(""))
        item["opening_hours"] = OpeningHours()
        for rule in response.xpath('//*[@class="opening-hours-day"]'):
            if day := rule.xpath("./span[1]/text()").get():
                item["opening_hours"].add_ranges_from_string(f"{day}: {rule.xpath('./span[2]/text()').get()}")

        yield from self.parse_item(item, response) or []

    def parse_item(self, item: Feature, response: Response, **kwargs) -> Iterable[Feature]:
        item["branch"] = response.xpath('//*[@class="restaurant-title"]/text()').get("")
        facilities = response.xpath('//*[@class="facility-name"]/text()').getall()
        apply_yes_no(Extras.WHEELCHAIR, item, "Wheelchair Access" in facilities)
        apply_yes_no(Extras.OUTDOOR_SEATING, item, "Outdoor Seating" in facilities)
        apply_yes_no(Extras.BABY_CHANGING_TABLE, item, "Baby Changing" in facilities)
        apply_yes_no(Extras.WIFI, item, "Wi-Fi" in facilities)
        yield item
