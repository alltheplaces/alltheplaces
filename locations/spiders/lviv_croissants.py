import re
from hashlib import sha1
from urllib.parse import unquote_plus

from scrapy import Selector, Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import DAYS_PL, DAYS_UA, OpeningHours
from locations.items import Feature


class LvivCroissantsSpider(Spider):
    name = "lviv_croissants"
    item_attributes = {"brand": "Lviv Croissants", "brand_wikidata": "Q116871093"}
    start_urls = [
        "https://lvivcroissants.com/ua/bakeries/",
        "https://lvivcroissants.com/pl/bakery/",
        "https://lvivcroissants.com/us/locations-page/",
    ]

    def parse(self, response: Response):
        if "/ua/" in response.url:
            yield from self.parse_ua(response)
        elif "/pl/" in response.url:
            yield from self.parse_pl(response)
        else:
            yield from self.parse_us(response)

    def make_item(self, street: str, lat: str, lon: str, url: str) -> Feature:
        item = Feature()
        item["ref"] = sha1(f"{street}|{lat}|{lon}".encode("utf-8")).hexdigest()
        item["street_address"] = street
        item["lat"] = lat.strip().rstrip(",").replace(",", ".")
        item["lon"] = lon.strip().rstrip(",").replace(",", ".")
        item["website"] = url
        apply_category(Categories.FAST_FOOD, item)
        return item

    def parse_ua(self, response: Response):
        cities = {}
        for option in response.css("select.select-city option"):
            if city_id := option.attrib.get("value"):
                name = re.sub(r"\s*\(\d+\)$", "", option.css("::text").get().strip())
                cities[city_id] = re.sub(r"^\w\.\s+", "", name)

        for store in response.css("div.addresses-block a[data-lat]"):
            item = self.make_item(
                store.attrib["data-add"], store.attrib["data-lat"], store.attrib["data-lng"], response.url
            )
            item["city"] = cities.get(store.attrib["data-city"])
            item["country"] = "UA"

            details = Selector(text=store.attrib["data-string"])
            item["phone"] = details.css(".map-phone a::text").get()
            hours = details.css(".map-working-hours::text").get().strip()
            if "ілодобово" in hours.lower():
                item["opening_hours"] = "24/7"
            elif "ачинено" not in hours.lower():
                if hours[0].isdigit():
                    hours = f"Пн-Нд {hours}"
                oh = OpeningHours()
                oh.add_ranges_from_string(hours.replace("–", "-"), days=DAYS_UA)
                item["opening_hours"] = oh
            yield item

    def parse_pl(self, response: Response):
        for store in response.css("div.locations__marker"):
            item = self.make_item(
                store.css("h3::text").get().strip(),
                store.attrib["data-lat"],
                store.attrib["data-lng"],
                response.url,
            )
            item["country"] = "PL"

            for detail in store.css("p.locations__marker-dets::text").getall():
                detail = detail.strip()
                if detail.startswith("+"):
                    item["phone"] = detail
                elif detail:
                    if detail[0].isdigit():
                        detail = f"Pn-Nd {detail}"
                    oh = OpeningHours()
                    oh.add_ranges_from_string(detail.replace("–", "-").replace("Cb", "Sb"), days=DAYS_PL)
                    item["opening_hours"] = oh

            for href in store.css("a::attr(href)").getall():
                if match := re.search(r", (\d{2}-\d{3}) ([^,]+),", unquote_plus(href)):
                    item["postcode"] = match.group(1)
                    item["city"] = match.group(2)
            yield item

    def parse_us(self, response: Response):
        for store in response.css("div.locations__marker"):
            address = store.css("p.locations__marker-address::text").get().strip()
            street, city, state_postcode = address.rsplit(", ", 2)
            item = self.make_item(street, store.attrib["data-lat"], store.attrib["data-lng"], response.url)
            item["branch"] = store.css(".big-heading::text").get().strip().removeprefix("Lviv Croissants").strip(" –-")
            item["city"] = city
            item["state"], item["postcode"] = state_postcode.split(" ")
            item["country"] = "US"

            for detail in store.css("p.locations__marker-dets::text").getall():
                detail = " ".join(detail.split())
                if detail.startswith("Phone:"):
                    item["phone"] = detail.removeprefix("Phone: ")
                elif detail.startswith("Opening hours:"):
                    hours = detail.removeprefix("Opening hours: ").split(" Christmas")[0]
                    oh = OpeningHours()
                    oh.add_ranges_from_string(hours.replace("–", "-"))
                    item["opening_hours"] = oh
            yield item
