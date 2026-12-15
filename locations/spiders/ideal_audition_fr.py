import re
from typing import Iterable

from scrapy import Request, Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import DAYS_FR, OpeningHours
from locations.items import Feature


class IdealAuditionFRSpider(Spider):
    name = "ideal_audition_fr"
    item_attributes = {"brand": "Ideal Audition", "brand_wikidata": "Q105178379"}
    allowed_domains = ["www.ideal-audition.fr"]
    start_urls = ["https://www.ideal-audition.fr/google-map-js-encours.php"]

    def parse(self, response: Response) -> Iterable[Request]:
        text = response.text
        liens = dict(re.findall(r"var\s+(lien_[a-zA-Z0-9_]+)\s*=\s*'([^']*)'", text))
        blocks = re.findall(
            r"var\s+myLatLng(\d+)\s*=\s*new\s+google\.maps\.LatLng\(\s*([-0-9.]+)\s*,\s*([-0-9.]+)\s*\)"
            r".*?title:\s*'([^']*)'"
            r".*?contentString\1\s*=\s*'([^']*)'"
            r".*?\+\s*(lien_[a-zA-Z0-9_]+)",
            text,
            re.S,
        )
        seen_urls: set[str] = set()
        for _, lat, lon, _, _, lien_var in blocks:
            href_match = re.search(r'href="([^"]+)"', liens.get(lien_var, ""))
            if not href_match:
                continue
            href = href_match.group(1).strip()
            url = response.urljoin(href)
            if url in seen_urls:
                continue
            seen_urls.add(url)
            yield Request(
                url,
                callback=self.parse_store,
                cb_kwargs={"lat": float(lat), "lon": float(lon), "ref": href},
            )

    def parse_store(self, response: Response, lat: float, lon: float, ref: str) -> Iterable[Feature]:
        info = response.css("section.centre-info")
        branch = (info.xpath('.//h2[@itemprop="name"]/text()').get() or "").strip()
        street_address = (info.xpath('.//*[@itemprop="streetAddress"]/text()').get() or "").strip()
        postcode = (info.xpath('.//*[@itemprop="postalCode"]/@content').get() or "").strip()
        city = (info.xpath('.//*[@itemprop="addressLocality"]/@content').get() or "").strip()
        country = (info.xpath('.//*[@itemprop="addressCountry"]/@content').get() or "FR").strip()
        phone = (
            (
                info.xpath('.//*[@itemprop="telephone"]/@content').get()
                or info.xpath('.//a[starts-with(@href, "tel:")]/@href').get()
                or ""
            )
            .replace("tel:", "")
            .strip()
        )
        email = (info.xpath('.//*[@itemprop="email"]/text()').get() or "").strip()

        oh = OpeningHours()
        days = response.css(".div_horaire .jour::text").getall()
        hours_list = response.css(".div_horaire .heure::text").getall()
        for raw_day, raw_hours in zip(days, hours_list):
            day_key = raw_day.strip().lower()
            day_code = DAYS_FR.get(day_key) or DAYS_FR.get(day_key.capitalize())
            if not day_code:
                continue
            text_hours = raw_hours.strip()
            if not text_hours or "ferm" in text_hours.lower():
                oh.set_closed(day_code)
                continue
            for h1, m1, h2, m2 in re.findall(r"(\d{1,2})[h:](\d{2})?\s*(?:à|-|–)\s*(\d{1,2})[h:](\d{2})?", text_hours):
                open_time = f"{int(h1):02d}:{m1 or '00'}"
                close_time = f"{int(h2):02d}:{m2 or '00'}"
                oh.add_range(day_code, open_time, close_time)

        item = Feature(
            ref=ref,
            name=self.item_attributes["brand"],
            branch=branch or None,
            lat=lat,
            lon=lon,
            street_address=street_address or None,
            postcode=postcode or None,
            city=city or None,
            country=country,
            phone=phone or None,
            email=email or None,
            website=response.url,
            opening_hours=oh if oh else None,
        )
        apply_category(Categories.SHOP_HEARING_AIDS, item)
        yield item
