import json
import re
from typing import Iterable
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
    start_urls = ["https://www.mrssporty.de/finde-deinen-club/"]

    def parse(self, response: Response, **kwargs) -> Iterable[Request]:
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
        if location["Montag"].startswith("folgt in"):  # Pre-sale, not open yet
            return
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
        for service, url in [
            (SocialMedia.FACEBOOK, location["Facebook"]),
            (SocialMedia.INSTAGRAM, location["Instagram"]),
        ]:
            if not re.search(r"\.com/?$|gclid|campaign_id", url):  # Bare domain or ad link
                set_social_media(item, service, url)
        oh = OpeningHours()
        for day in ["Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag"]:
            hours = re.sub(r"&amp;|&|\+|,|\bund\b", "/", location[day].replace("Uhr", ""))
            oh.add_ranges_from_string(f"{day} {hours}", days=DAYS_DE, delimiters=DELIMITERS_DE, closed=CLOSED_DE)
        item["opening_hours"] = oh
        apply_category(Categories.GYM, item)
        yield item
