from typing import Any

from chompjs import chompjs
from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.dict_parser import DictParser
from locations.hours import OpeningHours
from locations.linked_data_parser import LinkedDataParser
from locations.pipelines.address_clean_up import merge_address_lines
from locations.react_server_components import parse_rsc
from locations.spiders.caffe_nero import CaffeNeroSpider


class CaffeNeroGBSpider(Spider):
    name = "caffe_nero_gb"
    item_attributes = CaffeNeroSpider.item_attributes
    start_urls = ["https://www.caffenero.com/uk/stores"]
    custom_settings = {"ROBOTSTXT_OBEY": False}

    def parse(self, response: Response, **kwargs: Any) -> Any:
        websites = {
            element["item"]["name"]: element["item"]["url"]
            for ld in LinkedDataParser.iter_linked_data(response)
            if ld["@type"] == "ItemList"
            for element in ld["itemListElement"]
        }
        scripts = response.xpath("//script[starts-with(text(), 'self.__next_f.push')]/text()").getall()
        rsc = "".join(s for n, s in (chompjs.parse_js_object(script) for script in scripts) if isinstance(s, str))
        for store in DictParser.get_nested_key(dict(parse_rsc(rsc.encode())), "stores"):
            if not store["open"] or store["opening_soon"] or store["temp_closed"]:
                continue

            item = DictParser.parse(store)
            item["branch"] = item.pop("name")
            item["name"] = "Nero Express" if store["express"] else "Caffè Nero"
            item["street_address"] = merge_address_lines([store["address_1"], store["address_2"], store["address_3"]])
            item["website"] = websites[store["name"]]

            item["opening_hours"] = OpeningHours()
            for day in store["hours_regular"]:
                if day["open"] and day["close"]:
                    item["opening_hours"].add_range(day["day"], day["open"], day["close"])
                else:
                    item["opening_hours"].set_closed(day["day"])

            apply_yes_no(Extras.TAKEAWAY, item, store["takeaway"], False)
            apply_yes_no(Extras.DELIVERY, item, store["delivery"], False)
            apply_yes_no(Extras.WIFI, item, store["amenities"]["wifi"], False)
            apply_yes_no(Extras.TOILETS, item, store["amenities"]["toilet"], False)
            apply_yes_no(Extras.BABY_CHANGING_TABLE, item, store["amenities"]["baby_change"], False)
            apply_yes_no(Extras.SMOKING_AREA, item, store["amenities"]["smoking_area"], False)
            apply_yes_no(Extras.AIR_CONDITIONING, item, store["amenities"]["air_conditioned"], False)
            apply_yes_no(Extras.WHEELCHAIR, item, store["amenities"]["disabled_access"], False)
            apply_yes_no(Extras.TOILETS_WHEELCHAIR, item, store["amenities"]["disabled_toilet"], False)
            apply_yes_no(Extras.OUTDOOR_SEATING, item, store["amenities"]["outside_seating"], False)

            apply_category(Categories.COFFEE_SHOP, item)

            yield item
