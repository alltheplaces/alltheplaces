import re
from typing import Any

from chompjs import chompjs
from scrapy import Spider
from scrapy.http import JsonRequest, Response

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.dict_parser import DictParser
from locations.hours import OpeningHours
from locations.linked_data_parser import LinkedDataParser
from locations.pipelines.address_clean_up import merge_address_lines
from locations.react_server_components import parse_rsc


class CaffeNeroSpider(Spider):
    name = "caffe_nero"
    item_attributes = {"brand": "Caffè Nero", "brand_wikidata": "Q675808"}
    allowed_domains = ["caffenero.com", "greencaffenero.pl", "caffenerowebsite.blob.core.windows.net"]
    start_urls = [
        "https://www.caffenero.com/cy/stores",
        "https://www.caffenero.com/ie/stores",
        "https://www.greencaffenero.pl/pl/stores",
        "https://www.caffenero.com/se/stores",
        "https://www.caffenero.com/tr/stores",
        "https://www.caffenero.com/ae/stores",
        "https://www.caffenero.com/uk/stores",
        "https://www.caffenero.com/us/stores",
    ]
    custom_settings = {"ROBOTSTXT_OBEY": False}

    def parse(self, response: Response, **kwargs: Any) -> Any:
        if geojson := re.search(r"loadGeoJson\(\n\s+'(https://.+)', {", response.text):
            yield JsonRequest(geojson.group(1), callback=self.parse_geojson, meta={"root": response.url})
            return

        # The UK site is built with Next.js: its stores are in the page, in a different shape from the GeoJSON
        slugs = {
            element["item"]["name"]: element["item"]["url"].split("/")[-2]
            for ld in LinkedDataParser.iter_linked_data(response)
            if ld["@type"] == "ItemList"
            for element in ld["itemListElement"]
        }
        scripts = response.xpath("//script[starts-with(text(), 'self.__next_f.push')]/text()").getall()
        rsc = "".join(s for n, s in (chompjs.parse_js_object(script) for script in scripts) if isinstance(s, str))
        locations = [
            {
                "properties": store
                | {
                    "id": "uk-{}".format(store["id"]),  # These ids overlap with the GeoJSON storeIDs
                    "slug": slugs[store["name"]],
                    "street_address": merge_address_lines([store["address_1"], store["address_2"], store["address_3"]]),
                    "status": store,
                    "hoursRegular": {
                        day["day"]: {"open": day["open"] or "closed", "close": day["close"] or "closed"}
                        for day in store["hours_regular"]
                    },
                },
                "geometry": {"type": "Point", "coordinates": [store["longitude"], store["latitude"]]},
            }
            for store in DictParser.get_nested_key(dict(parse_rsc(rsc.encode())), "stores")
        ]
        yield from self.parse_locations(locations, response.url, response.url)

    def parse_geojson(self, response: Response, **kwargs: Any) -> Any:
        yield from self.parse_locations(response.json()["features"], response.meta["root"], response.url)

    def parse_locations(self, locations: list[dict], root: str, source: str) -> Any:
        for location in locations:
            if (
                not location["properties"]["status"]["open"]
                or location["properties"]["status"]["opening_soon"]
                or location["properties"]["status"]["temp_closed"]
            ):
                continue

            item = DictParser.parse(location["properties"])
            item["geometry"] = location["geometry"]
            item["branch"] = item.pop("name")
            item["website"] = "{}/{}/".format(root, location["properties"]["slug"])

            if location["properties"]["status"]["express"]:
                item["name"] = "Nero Express"
            elif "stores-pl.json" in source:
                item["name"] = "Green Caffè Nero"
            else:
                item["name"] = "Caffè Nero"

            item["opening_hours"] = OpeningHours()
            for day_name, day_hours in location["properties"]["hoursRegular"].items():
                if day_name == "holiday":
                    continue
                if day_hours["open"] == "closed" or day_hours["close"] == "closed":
                    item["opening_hours"].set_closed(day_name)
                else:
                    item["opening_hours"].add_range(day_name, day_hours["open"][:5], day_hours["close"][:5])

            apply_yes_no(Extras.TAKEAWAY, item, location["properties"]["status"]["takeaway"], False)
            apply_yes_no(Extras.DELIVERY, item, location["properties"]["status"]["delivery"], False)
            apply_yes_no(Extras.WIFI, item, location["properties"]["amenities"]["wifi"], False)
            apply_yes_no(Extras.TOILETS, item, location["properties"]["amenities"]["toilet"], False)
            apply_yes_no(Extras.BABY_CHANGING_TABLE, item, location["properties"]["amenities"]["baby_change"], False)
            apply_yes_no(Extras.SMOKING_AREA, item, location["properties"]["amenities"]["smoking_area"], False)
            apply_yes_no(Extras.AIR_CONDITIONING, item, location["properties"]["amenities"]["air_conditioned"], False)
            apply_yes_no(Extras.WHEELCHAIR, item, location["properties"]["amenities"].get("disabled_access"), False)
            apply_yes_no(Extras.TOILETS_WHEELCHAIR, item, location["properties"]["amenities"]["disabled_toilet"], False)
            apply_yes_no(Extras.OUTDOOR_SEATING, item, location["properties"]["amenities"]["outside_seating"], False)

            apply_category(Categories.COFFEE_SHOP, item)

            yield item
