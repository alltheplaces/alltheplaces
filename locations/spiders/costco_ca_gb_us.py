from typing import Iterable

from scrapy.http import Response
from unidecode import unidecode

from locations.categories import Categories, Extras, Fuel, apply_category, apply_yes_no
from locations.hours import DAYS_FROM_SUNDAY, OpeningHours
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider
from locations.pipelines.address_clean_up import merge_address_lines
from locations.user_agents import BROWSER_DEFAULT

# Don't specify a brand name so that NSI matching will pick the correct
# localised brand name.
COSTCO_SHARED_ATTRIBUTES = {"brand_wikidata": "Q715583"}


class CostcoCAGBUSSpider(JSONBlobSpider):
    name = "costco_ca_gb_us"
    item_attributes = {"brand": "Costco"} | COSTCO_SHARED_ATTRIBUTES
    allowed_domains = ["ecom-api.costco.com"]
    start_urls = [
        "https://ecom-api.costco.com/core/warehouse-locator/v1/warehouses.json?latitude=0&longitude=0&limit=5000"
    ]
    locations_key = "warehouses"
    custom_settings = {
        "DEFAULT_REQUEST_HEADERS": {
            "Origin": "https://www.costco.com",
            "Referer": "https://www.costco.com/",
            "client-identifier": "7c71124c-7bf1-44db-bc9d-498584cd66e5",
        },
        "ROBOTSTXT_OBEY": False,
        "USER_AGENT": BROWSER_DEFAULT,
    }

    def pre_process_data(self, feature: dict) -> None:
        feature.update(feature.pop("address"))
        if len(feature["name"]) > 0:
            feature["branch"] = feature["name"][0]["value"]
        feature.pop("name", None)

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        item["ref"] = feature.get("warehouseId")
        item["branch"] = feature.get("branch")
        item["street_address"] = merge_address_lines([feature.get("line1"), feature.get("line2")])
        item["state"] = feature.get("territory")

        slug_branch_name = unidecode(item["branch"]).lower().replace(" ", "-")
        slug_city_name = unidecode(item["city"]).lower().replace(" ", "-")
        slug_state_code = None
        if item.get("state"):
            slug_state_code = item["state"].lower()
        if feature.get("subType") and feature["subType"].get("code") == "Business Center":
            # Costco allowing business customers
            if item["country"] == "US":
                # Reference: https://github.com/osmlab/name-suggestion-index/issues/11251
                item["name"] = "Costco Business Center"
            else:
                item["name"] = "Costco Business Centre"
            item["website"] = "https://www.costcobusinessdelivery.com/warehouse-locations/{}-{}-{}-{}.html".format(
                slug_branch_name, slug_city_name, slug_state_code, item["ref"]
            )
        else:
            # Costco allowing retail customers
            item["name"] = "Costco"
            if item["country"] == "US":
                item["website"] = "https://www.costco.com/warehouse-locations/{}-{}-{}.html".format(
                    slug_branch_name, slug_state_code, item["ref"]
                )
            elif item["country"] == "CA":
                item["website"] = "https://www.costco.ca/warehouse-locations/{}-{}-{}.html".format(
                    slug_branch_name, slug_state_code, item["ref"]
                )
            elif item["country"] == "GB":
                slug_branch_name = "".join(map(str.title, item["branch"].split())).removesuffix("Uk")
                item["website"] = "https://www.costco.co.uk/store-finder/{}".format(slug_branch_name)

        item["opening_hours"] = self.parse_hours(feature.get("hours", []))

        services = {service["code"]: service for service in feature.get("services") or []}
        if gas := services.get("gas"):
            fuel_station = self.build_service_item(item, gas, "_FUEL")
            apply_yes_no(Fuel.DIESEL, fuel_station, "diesel" in services)
            apply_category(Categories.FUEL_STATION, fuel_station)
            yield fuel_station
        if pharmacy := services.get("pharmacy"):
            pharmacy_item = self.build_service_item(item, pharmacy, "_PHARMACY")
            apply_category(Categories.PHARMACY, pharmacy_item)
            yield pharmacy_item

        apply_category(Categories.SHOP_WHOLESALE, item)
        apply_yes_no(Extras.VEHICLE_TYRE_SERVICES, item, "auto" in services)
        if opening_date := feature.get("openingDate"):
            item["extras"]["start_date"] = opening_date

        yield item

    def build_service_item(self, item: Feature, service: dict, ref_suffix: str) -> Feature:
        service_item = item.deepcopy()
        service_item["ref"] = f"{item['ref']}{ref_suffix}"
        service_item.pop("name", None)
        if phone := service.get("phone"):
            service_item["phone"] = phone
        service_item["opening_hours"] = self.parse_hours(service.get("hours", []))
        return service_item

    def parse_hours(self, rules: list[dict]) -> OpeningHours:
        oh = OpeningHours()
        for rule in rules:
            title = rule["title"][0]["value"]
            if title.startswith("Business ") or "HOLIDAY" in title.upper():
                continue
            for day_number in rule["weekDays"]:
                day = DAYS_FROM_SUNDAY[day_number - 1]
                if rule["hoursType"]["code"] == "open":
                    oh.add_range(day, rule["open"], rule["close"], "%H:%M:%S")
                elif rule["hoursType"]["code"] == "close":
                    oh.set_closed(day)
        return oh
