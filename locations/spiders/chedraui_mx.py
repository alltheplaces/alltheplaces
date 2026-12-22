import re
from typing import Any, AsyncIterator

from scrapy import Spider
from scrapy.http import JsonRequest, Response

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.geo import country_iseadgg_centroids
from locations.hours import DAYS_FROM_SUNDAY, OpeningHours

QUERY = """
query getStores($latitude: Float, $longitude: Float) @context(sender: "vtex.store-locator@0.10.15") {
  getStores(latitude: $latitude, longitude: $longitude) @context(provider: "vtex.store-locator") {
    items {
      id
      name
      isActive
      address {
        postalCode
        city
        state
        neighborhood
        street
        number
        location {
          latitude
          longitude
        }
      }
      businessHours {
        dayOfWeek
        openingTime
        closingTime
      }
    }
  }
}
"""


class ChedrauiMXSpider(Spider):
    name = "chedraui_mx"
    item_attributes = {"brand": "Chedraui", "brand_wikidata": "Q2961952"}
    allowed_domains = ["www.chedraui.com.mx"]

    async def start(self) -> AsyncIterator[JsonRequest]:
        for lat, lon in country_iseadgg_centroids("MX", 158):
            yield JsonRequest(
                url="https://www.chedraui.com.mx/_v/public/graphql/v1",
                data={"query": QUERY, "variables": {"latitude": lat, "longitude": lon}},
            )

    def parse(self, response: Response, **kwargs: Any) -> Any:
        for location in response.json()["data"]["getStores"]["items"]:
            if not location["isActive"]:
                continue
            address = location.pop("address")
            location.update(address)
            location["lat"] = address["location"]["latitude"]
            location["lon"] = address["location"]["longitude"]
            item = DictParser.parse(location)
            item["street_address"] = " ".join(filter(None, [address["street"], address["number"]]))
            item["branch"] = " ".join(re.sub(r"\bCHEDRAUI\b", "", location["name"]).split()).title()
            item.pop("name", None)
            item.pop("street", None)
            item.pop("housenumber", None)

            item["opening_hours"] = OpeningHours()
            try:
                for rule in location["businessHours"]:
                    item["opening_hours"].add_range(
                        DAYS_FROM_SUNDAY[rule["dayOfWeek"]],
                        rule["openingTime"],
                        rule["closingTime"],
                        time_format="%H:%M:%S",
                    )
            except (KeyError, ValueError, IndexError):
                item["opening_hours"] = None

            apply_category(Categories.SHOP_SUPERMARKET, item)
            yield item
