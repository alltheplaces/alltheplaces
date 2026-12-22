from typing import AsyncIterator, Iterable

from scrapy.http import JsonRequest

from locations.geo import point_locations
from locations.items import Feature, set_closed
from locations.storefinders.rio_seo import RioSeoSpider


class PandoraSpider(RioSeoSpider):
    name = "pandora"
    item_attributes = {"brand": "Pandora", "brand_wikidata": "Q2241604"}
    end_point = "https://maps.pandora.net"
    radius = 346

    async def start(self) -> AsyncIterator[JsonRequest]:
        for lat, lng in point_locations("earth_centroids_iseadgg_346km_radius.csv"):
            yield JsonRequest(
                f"{self.end_point}/api/getAsyncLocations?template={self.template}&level={self.template}&radius={self.radius}&limit={self.limit}&lat={lat}&lng={lng}",
                callback=self.parse,
            )

    def post_process_feature(self, feature: Feature, location: dict) -> Iterable[Feature]:
        if location.get("Store Type_CS") == "Authorized Retailers":
            return
        feature["phone"] = location.get("location_phone") or location.get("local_phone")
        postcode = location.get("location_post_code") or location.get("post_code")
        if postcode and not postcode.replace("0", "").strip():
            postcode = None  # Placeholder like "0000" or "00000"
        feature["postcode"] = postcode
        feature["country"] = feature["ref"][:2].upper()
        if indy_url := location.get("indy_url"):
            if indy_url.startswith("//"):
                indy_url = "https:" + indy_url
            if indy_url.startswith("http"):
                feature["website"] = indy_url
        feature["branch"] = feature.pop("name").removeprefix("Pandora ").removeprefix("Store ").removeprefix("@ ")
        if feature["branch"].lower().endswith("-closed"):
            feature["branch"] = feature["branch"][: -len("-closed")].rstrip()
            set_closed(feature)
        yield feature
