import json
import re
from typing import AsyncIterator, Iterable
from urllib.parse import unquote

import chompjs
from scrapy import Selector, Spider
from scrapy.http import Request, Response

from locations.categories import Categories, apply_category
from locations.hours import CLOSED_DE, DAYS_DE, DELIMITERS_DE, OpeningHours
from locations.items import Feature, SocialMedia, set_social_media


class MrsSportySpider(Spider):
    name = "mrs_sporty"
    item_attributes = {"brand": "Mrs. Sporty", "brand_wikidata": "Q100718953"}
    start_urls = [
        "https://www.mrssporty.de/finde-deinen-club/",
        "https://www.mrssporty.at/finde-deinen-club/",
        "https://www.mrssporty.ch/finde-deinen-club/",
    ]

    async def start(self) -> AsyncIterator[Request]:
        for url in self.start_urls:
            yield Request(url, callback=self.parse_club_finder)
        yield Request("https://mrssporty.it/wp-json/wpgmza/v1/markers", callback=self.parse_it)

    def parse_club_finder(self, response: Response, **kwargs) -> Iterable[Request]:
        maps = json.loads(unquote(re.search(r'greyd\.setup\.maps\s*=\s*"([^"]*)"', response.text).group(1)))
        for location in maps["locations"]:
            club_url = Selector(text=location["content_result"]).xpath("//@data-href").get()
            yield Request(
                club_url,
                callback=self.parse_club,
                cb_kwargs={"lat": location["lat"], "lon": location["lon"]},
            )

    def parse_club(self, response: Response, lat: str, lon: str) -> Iterable[Feature]:
        data = chompjs.parse_js_object(response.xpath('//*[contains(text(),"sportyClubData ")]/text()').get())
        location = data["stammdaten"]
        item = Feature()
        item["branch"] = data["clubtitle"]
        item["street_address"] = location["Strasse"]
        item["postcode"] = location["PLZ"]
        item["city"] = location["Stadt"]
        item["phone"] = location["Telefonnummer"]
        item["email"] = location["Email"]
        item["lat"] = lat
        item["lon"] = lon
        item["ref"] = item["website"] = response.url
        set_social_media(item, SocialMedia.FACEBOOK, location["Facebook"])
        set_social_media(item, SocialMedia.INSTAGRAM, location["Instagram"])
        item["opening_hours"] = self.parse_hours(location)
        apply_category(Categories.GYM, item)
        yield item

    def parse_it(self, response: Response, **kwargs) -> Iterable[Feature]:
        for location in response.json():
            item = Feature()
            item["ref"] = location["id"]
            item["branch"] = location["title"].replace("Mrs.Sporty", "").strip()
            item["addr_full"] = location["address"]
            item["lat"] = location["lat"]
            item["lon"] = location["lng"]
            item["country"] = "IT"
            apply_category(Categories.GYM, item)
            yield item

    def parse_hours(self, location: dict) -> OpeningHours:
        oh = OpeningHours()
        for day in ["Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag"]:
            oh.add_ranges_from_string(
                f"{day} {location[day].replace(' und ', ' / ')}",
                days=DAYS_DE,
                delimiters=DELIMITERS_DE,
                closed=CLOSED_DE,
            )
        return oh
