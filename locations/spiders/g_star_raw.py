import re

import scrapy

from locations.hours import DAYS_FULL, OpeningHours
from locations.items import Feature


class GStarRawSpider(scrapy.Spider):
    name = "g_star_raw"
    item_attributes = {"brand": "G-Star Raw", "brand_wikidata": "Q1484081"}
    allowed_domains = ["g-star.com"]
    start_urls = ["https://www.g-star.com/en_us/find-a-store/g-star-raw-brand-store"]

    def parse(self, response):
        countries = response.xpath('//script[@class="localeSelector-country-options"]').get()
        # The first listed language is the country's default locale, e.g. "fr_fr".
        # Asking in that locale gives store page links in the same locale.
        for country, locale in re.findall(r'value="([a-z]{2})"[^>]*data-languages="([A-Z]{2}_[A-Z]{2})', countries):
            url = f"https://www.g-star.com/{locale.lower()}/find-a-store/getstores?country_iso={country.upper()}&output_details=1"
            yield scrapy.Request(url=url, callback=self.parse_store)

    def parse_store(self, response):
        for data in response.json().get("results"):
            if "Mono" in data.get("storeFinderCategory"):
                item = Feature()
                item["ref"] = data.get("storeId")
                if name := data.get("name"):
                    item["name"] = re.sub(r"\s+relocation$", "", name, flags=re.IGNORECASE).strip()
                item["phone"] = data.get("telephoneNumber")
                item["street_address"] = data.get("address", {}).get("streetname")
                item["city"] = data.get("address", {}).get("city")
                item["state"] = data.get("address", {}).get("state")
                item["postcode"] = data.get("address", {}).get("postalCode")
                item["country"] = data.get("address", {}).get("country")
                item["lat"] = data.get("latitude")
                item["lon"] = data.get("longitude")
                item["website"] = (
                    f'https://www.g-star.com{data.get("contentPageUrl")}' if data.get("contentPageUrl") else None
                )
                oh = OpeningHours()
                for day in DAYS_FULL:
                    oh.add_range(
                        day=day.lower(),
                        open_time=data.get(day.lower()).split(" - ")[0],
                        close_time=data.get(day.lower()).split(" - ")[-1],
                        time_format=(
                            "%I:%M %p" if "PM" in data.get(day.lower()) or "AM" in data.get(day.lower()) else "%H:%M"
                        ),
                    )

                item["opening_hours"] = oh

                yield item
