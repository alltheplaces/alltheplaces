import math
from typing import Any, AsyncIterator

from scrapy import Request, Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.geo import country_iseadgg_centroids, vincenty_distance
from locations.hours import CLOSED_FR, DAYS_FR, DELIMITERS_FR, OpeningHours
from locations.items import Feature


class TrouverLaPresseFRSpider(Spider):
    name = "trouver_la_presse_fr"
    BRANDS = {
        "Maison De La Presse": {"brand": "Maison de la Presse", "brand_wikidata": "Q62085960"},
        "Mag Presse": {"brand": "Mag Presse"},
    }
    # The store list shows the 40 stores nearest to the location in a cookie.
    # A saturated search is covered again with 7 circles of half the radius.
    MAX_STORES = 40
    START_RADIUS_KM = 24
    MIN_RADIUS_KM = 0.2

    async def start(self) -> AsyncIterator[Request]:
        for lat, lon in country_iseadgg_centroids("FR", self.START_RADIUS_KM):
            yield self.make_request(lat, lon, self.START_RADIUS_KM)

    def make_request(self, lat: float, lon: float, radius_km: float) -> Request:
        return Request(
            f"https://trouverlapresse.com/stores?lat={lat:.5f}&lon={lon:.5f}",
            headers={"Cookie": f"zeens_userLocation=userAddress=x&latitude={lat:.5f}&longitude={lon:.5f}"},
            meta={"lat": lat, "lon": lon, "radius_km": radius_km, "dont_merge_cookies": True},
        )

    def parse(self, response: Response, **kwargs: Any) -> Any:
        stores = response.xpath('//a[contains(@id, "_lnkDetail_")]')
        for store in stores:
            name = store.xpath('.//span[contains(@id, "_lblStoreName_")]/text()').get()
            if "Presse" not in name and name != "Kiosque":
                # Press counters in supermarkets, bookshops and fuel stations, or Relay (see relay_fr)
                continue
            yield response.follow(
                store.xpath("@href").get(),
                self.parse_store,
                cb_kwargs={"addr": store.xpath('.//span[contains(@id, "_lblStoreDetails_")]/text()').get()},
            )

        radius_km = response.meta["radius_km"]
        if len(stores) < self.MAX_STORES:
            return
        distance = stores[-1].xpath('.//span[contains(@id, "_lblStoreDistance_")]/text()').get().replace(",", ".")
        covered_km = float(distance.split()[0]) / (1 if distance.endswith(" km") else 1000)
        lat, lon = response.meta["lat"], response.meta["lon"]
        while covered_km < radius_km and radius_km > self.MIN_RADIUS_KM:
            for bearing in range(0, 360, 60):
                child_lat, child_lon = vincenty_distance(lat, lon, radius_km * math.sqrt(3) / 2, bearing)
                yield self.make_request(child_lat, child_lon, radius_km / 2)
            radius_km /= 2

    def parse_store(self, response: Response, addr: str) -> Any:
        item = Feature()
        item["ref"] = response.url.split("/")[4]
        item["name"] = response.xpath('//span[@id="mainPage_lblStoreName"]/text()').get()
        item["street_address"] = response.xpath('//span[@id="storeAddress"]/text()').get()
        item["postcode"], item["city"] = addr.split(" ", 1)
        item["lat"] = response.xpath('//input[@id="hdnLat"]/@value').get()
        item["lon"] = response.xpath('//input[@id="hdnLng"]/@value').get()
        phone = response.xpath('//i[contains(@class, "fa-phone")]/following-sibling::text()').get().strip()
        if phone != "Numéro de téléphone non disponible":
            item["phone"] = phone
        item.update(self.BRANDS.get(item["name"], {}))

        item["opening_hours"] = OpeningHours()
        for rule in response.xpath('//*[contains(@id, "_lblOpeningLabel_")]'):
            # Day 8 is public holidays, which follow Sunday
            days = rule.xpath("text()").get().replace(" au 8", " au dimanche")
            hours = rule.xpath('following::span[contains(@id, "_lblOpeningHours_")][1]/text()').get()
            item["opening_hours"].add_ranges_from_string(
                f"{days} {hours.replace('h', ':')}", days=DAYS_FR, delimiters=DELIMITERS_FR, closed=CLOSED_FR
            )

        apply_category(Categories.SHOP_NEWSAGENT, item)
        yield item
