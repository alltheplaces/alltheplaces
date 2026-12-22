from typing import AsyncIterator, Iterable

from scrapy.http import JsonRequest

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.items import Feature
from locations.spiders.posti_fi import PostiFISpider

SERVICE_POINT_QUERY = """
query ServicePoints($southWestLatitude: Float!, $southWestLongitude: Float!, $northEastLatitude: Float!, $northEastLongitude: Float!) {
  findServicePointLocations(
    acceptLanguage: ["et", "lv", "lt", "en"]
    includeHiddenServicePoints: false
    queryParams: {
      limit: 50
      filter: { siteAccess: PUBLIC }
      rectangle: {
        southWestLatitude: $southWestLatitude
        southWestLongitude: $southWestLongitude
        northEastLatitude: $northEastLatitude
        northEastLongitude: $northEastLongitude
      }
    }
  ) {
    servicePoints {
      pupCode
      status
      sapProfile { code }
      addresses { publicName streetAddress postcode city specificLocation countryCode languageCode }
      capabilities { name value }
      availability {
        openingHours { opens closes closed dayOfWeek open24h }
      }
      coordinates { latitude longitude }
    }
  }
}
"""

# Parcel lockers. In Estonia 91 are the lockers with a keypad ("klahvistikuga").
PARCEL_LOCKER_CODES = {"90", "91"}
# Parcel points in partner shops ("PAKIPUNKT").
PARTNER_CODES = {"0"}

LANGUAGES = {"EE": "et", "LV": "lv", "LT": "lt"}


class SmartpostiSpider(PostiFISpider):
    name = "smartposti"
    item_attributes = {"brand": "SmartPosti", "brand_wikidata": "Q132157239"}
    # lon_min, lat_min, lon_max, lat_max of Estonia, Latvia and Lithuania.
    BALTIC_BOUNDS = (20.8013, 53.8013, 28.3013, 59.8013)
    # Non-public points are removed after the limit of 50, which leaves as few
    # as 39 in a full cell here; totals are the same at 20 and at 10.
    SERVICE_POINT_SPLIT_AT = 20

    async def start(self) -> AsyncIterator[JsonRequest]:
        await self.refresh_token()
        yield self.make_request("service_point", self.BALTIC_BOUNDS)

    def make_request(self, kind: str, bounds: tuple[float, float, float, float]) -> JsonRequest:
        request = super().make_request(kind, bounds)
        lon_min, lat_min, lon_max, lat_max = (self.non_integer(v) for v in bounds)
        return request.replace(
            data={
                "query": SERVICE_POINT_QUERY,
                "variables": {
                    "southWestLatitude": lat_min,
                    "southWestLongitude": lon_min,
                    "northEastLatitude": lat_max,
                    "northEastLongitude": lon_max,
                },
            }
        )

    def parse_service_point(self, location: dict) -> Iterable[Feature]:
        addresses = location["addresses"]
        country = addresses[0].get("countryCode")
        if country not in LANGUAGES:
            # Finnish service points are collected by posti_fi.
            return
        address = next((a for a in addresses if a.get("languageCode") == LANGUAGES[country]), addresses[0])
        public_name = (address.get("publicName") or "").strip()
        if "udrop" in public_name.lower():
            # uDrop lockers are a network shared by several couriers, collected by venipak.
            return

        item = Feature()
        item["ref"] = location["pupCode"]
        item["lat"] = location["coordinates"]["latitude"]
        item["lon"] = location["coordinates"]["longitude"]
        item["street_address"] = address.get("streetAddress")
        item["postcode"] = address.get("postcode")
        item["city"] = address.get("city")
        item["country"] = country
        if address.get("specificLocation"):
            item["extras"]["description"] = address["specificLocation"]
        item["opening_hours"] = self.parse_opening_hours(location["availability"]["openingHours"])

        capabilities = {}
        for capability in location.get("capabilities") or []:
            capabilities.setdefault(capability["name"], set()).add(capability["value"])
        apply_yes_no(
            Extras.PARCEL_MAIL_IN, item, bool(capabilities.get("parcelDropoff", set()) - {"NO_DROPOFF"}), False
        )
        apply_yes_no(Extras.PARCEL_PICKUP, item, "AVAILABLE" in capabilities.get("parcelPickup", set()), False)

        code = location["sapProfile"]["code"]
        if code in PARCEL_LOCKER_CODES:
            apply_category(Categories.PARCEL_LOCKER, item)
            item["branch"] = (
                public_name.removeprefix("SmartPosti pakomāts ")
                .removeprefix("SmartPosti kiosks ")
                .removeprefix("SmartPosti paku māja ")
                .removeprefix("SmartPosti ")
                .removesuffix(" (klahvistikuga)")
                .strip()
            )
        elif code in PARTNER_CODES:
            apply_category(Categories.GENERIC_POI, item)
            item["name"] = public_name.removeprefix("PAKIPUNKT ").strip()
            # Run by the host shop, so the shop is not branded SmartPosti.
            item["brand"] = item["brand_wikidata"] = None
            item["extras"]["post_office"] = "post_partner"
            item["extras"]["post_office:brand"] = self.item_attributes["brand"]
            item["extras"]["post_office:brand:wikidata"] = self.item_attributes["brand_wikidata"]
        else:
            return
        yield item
