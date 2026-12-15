import re
from typing import Any

from scrapy import Spider
from scrapy.http import JsonRequest, Response

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.dict_parser import DictParser
from locations.hours import OpeningHours
from locations.items import set_closed


class PizzaHutMYSpider(Spider):
    name = "pizza_hut_my"
    PIZZA_HUT = {"brand": "Pizza Hut", "brand_wikidata": "Q191615"}
    PIZZA_HUT_DELIVERY = {"brand": "Pizza Hut Delivery", "brand_wikidata": "Q191615"}
    item_attributes = PIZZA_HUT
    start_urls = ["https://www.pizzahut.com.my/sections/localization"]
    custom_settings = {"ROBOTSTXT_OBEY": False}

    def parse(self, response: Response, **kwargs: Any) -> Any:
        token = re.search(r"\"authorizationHeader\":\"Bearer\s+(.+?)\"", response.text).group(1)
        yield JsonRequest(
            url=f"https://www.pizzahut.com.my/api/service/application/graphql/",
            headers={"Authorization": f"Bearer {token}"},
            data={
                "query": """query stores(
                    $city: String,
                    $latitude: Float,
                    $longitude: Float,
                    $pageNo: Int,
                    $pageSize: Int,
                    $query: String,
                    $range: Int
                ) {
                    stores(
                        city: $city
                        latitude: $latitude
                        longitude: $longitude
                        pageNo: $pageNo
                        pageSize: $pageSize
                        query: $query
                        range: $range
                    ) {
                        items {
                            address
                            city
                            country
                            name
                            pincode
                            postal_code
                            state
                            store_code
                            store_email
                            uid
                            tags
                            manager_contact
                            company_id
                            display_name
                            store_type
                            auto_invoice
                            credit_note
                            stage
                            bulk_shipment
                            default_order_acceptance_timing
                            auto_assign_courier_partner
                            lat_long {
                                coordinates
                                type
                            }
                            order_acceptance_timing {
                                open
                                weekday
                                opening {
                                    hour
                                    minute
                                }
                                closing {
                                    hour
                                    minute
                                }
                            }
                            contacts {
                                country_code
                                number
                            }
                            contact_numbers {
                                country_code
                                number
                            }
                        }
                        page {
                            current
                            next_id
                            has_previous
                            has_next
                            item_total
                            type
                            size
                        }
                    }
                }""",
                "variables": {
                    "latitude": None,
                    "longitude": None,
                    "pageNo": 1,
                    "pageSize": 1500,
                    "range": 15000,
                    "query": "",
                },
            },
            callback=self.parse_locations,
        )

    def parse_locations(self, response: Response, **kwargs: Any) -> Any:
        for location in response.json()["data"]["stores"]["items"]:
            item = DictParser.parse(location)
            item["geometry"] = location["lat_long"]
            item["phone"] = "; ".join(
                [str(contact["country_code"]) + str(contact["number"]) for contact in location.get("contacts", [])]
            )
            item["branch"] = item.pop("name", "").split("(")[0].strip().replace("FCD ", "")
            if "[CLOSED]" in item["branch"].upper():
                item["branch"] = item["branch"].replace("[Closed]", "").replace("[CLOSED]", "").strip()
                set_closed(item)
            item["name"] = "Pizza Hut"
            category = Categories.FAST_FOOD
            for label in [
                "Pizza Hut Delivery",
                "Pizza Hut Xpress",
                "Pizza Hut Restaurant",
                "Pizza Hut Shell",
                "Pizza Hut",
            ]:
                if label in item["branch"].title():
                    item["branch"] = item["branch"].title().removeprefix(f"{label} ")
                    item["name"] = label.removesuffix(" Restaurant").removesuffix(" Shell")
                    if label == "Pizza Hut Delivery":
                        item.update(self.PIZZA_HUT_DELIVERY)
                    if label in ["Pizza Hut Restaurant", "Pizza Hut Shell"]:
                        category = Categories.RESTAURANT
                    break
            apply_category(category, item)
            service_tags = location.get("tags") or []
            apply_yes_no(Extras.TAKEAWAY, item, "pickup" in service_tags)
            apply_yes_no(Extras.DELIVERY, item, "delivery" in service_tags)

            timing = location.get("order_acceptance_timing") or []
            try:
                item["opening_hours"] = self.parse_opening_hours(timing)
            except Exception as e:
                self.logger.warning(f"Failed to parse hours: {timing}, {e}")

            yield item

    def parse_opening_hours(self, rules: list[dict]) -> OpeningHours:
        opening_hours = OpeningHours()
        for rule in rules:
            opening, closing = rule["opening"], rule["closing"]
            opening_hours.add_range(
                rule["weekday"],
                f'{opening["hour"]:02d}:{opening["minute"]:02d}',
                f'{closing["hour"]:02d}:{closing["minute"]:02d}',
            )
        return opening_hours
