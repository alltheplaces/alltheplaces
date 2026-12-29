import json
import re
from html import unescape

import scrapy

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours
from locations.items import Feature
from locations.pipelines.address_clean_up import clean_address


class TijuanaFlatsSpider(scrapy.Spider):
    name = "tijuana_flats"
    item_attributes = {"brand": "Tijuana Flats", "brand_wikidata": "Q7801833"}
    allowed_domains = ["tijuanaflats.com"]
    start_urls = ("https://www.tijuanaflats.com/locations",)

    def parse(self, response):
        data = json.loads(response.xpath('//tjs-view-locations/attribute::*[name()=":locations"]').get())
        for row in data:
            properties = {
                "ref": row["slug"],
                "branch": unescape(row["title"]["rendered"]),
                "lat": row["acf"]["physical_location"]["lat"],
                "lon": row["acf"]["physical_location"]["lng"],
                "street_address": clean_address([row["acf"]["address_1"], row["acf"]["address_2"]]),
                "city": row["acf"]["city"],
                "state": row["acf"]["state"],
                "postcode": row["acf"]["zip"],
                "phone": row["acf"]["contact_phone"],
                "email": row["acf"]["contact_email"] or None,
                "website": f'https://www.tijuanaflats.com/locations/{row["slug"]}',
            }
            try:
                properties["opening_hours"] = self.parse_opening_hours(row["acf"]["hours_of_operation"])
            except Exception as e:
                self.logger.warning(f"Failed to parse opening hours: {e}")
                self.crawler.stats.inc_value("atp/hours/failed")
            item = Feature(**properties)
            apply_category(Categories.RESTAURANT, item)
            yield item

    @staticmethod
    def parse_opening_hours(rules: str) -> OpeningHours:
        oh = OpeningHours()
        rules = re.sub(r"<br\s*/?>", " ; ", rules).replace("\u2013", "-")
        rules = re.sub(r"\btill\b", "-", rules, flags=re.IGNORECASE)
        oh.add_ranges_from_string(rules)
        return oh
