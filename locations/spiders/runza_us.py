from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.hours import DAYS, OpeningHours
from locations.json_blob_spider import JSONBlobSpider
from locations.pipelines.address_clean_up import merge_address_lines


class RunzaUSSpider(JSONBlobSpider):
    name = "runza_us"
    item_attributes = {"brand": "Runza", "brand_wikidata": "Q108795782"}
    start_urls = [
        "https://drupal.runza.com/api/locations?proximity[value]=15&proximity[source_configuration][origin][lat]=&proximity[source_configuration][origin][lon]="
    ]

    def post_process_item(self, item, response, location):
        point = location["field_lat_lon"][0]
        if (point["lat"], point["lon"]) != (1, 1):
            item["lat"] = point["lat"]
            item["lon"] = point["lon"]
        item["street_address"] = merge_address_lines(
            [location["field_address"][0]["address_line1"], location["field_address"][0]["address_line2"]]
        )
        item["city"] = location["field_address"][0]["locality"]
        item["state"] = location["field_address"][0]["administrative_area"]
        item["postcode"] = location["field_address"][0]["postal_code"]
        item["ref"] = location["uuid"][0]["value"]
        item.pop("name", None)

        apply_category(Categories.FAST_FOOD, item)
        apply_yes_no(Extras.DELIVERY, item, bool(location["field_food_delivery_services"]))

        if location["field_hide_dining_room_hours"][0]["value"] is False:
            oh = OpeningHours()
            for day in range(0, 7):
                day_hours = location["field_dining_room_hours"][day]

                if not day_hours:
                    continue

                open_time = day_hours.get("starthours")
                close_time = day_hours.get("endhours")
                if not open_time:
                    continue
                if not close_time:
                    continue

                oh.add_range(
                    day=DAYS[day],
                    open_time=f"{open_time}",
                    close_time=f"{close_time}",
                    time_format="%H%M",
                )
            item["opening_hours"] = oh

        if location["field_hide_drive_thru_hours"][0]["value"] is False:
            apply_yes_no(Extras.DRIVE_THROUGH, item, True)
            oh = OpeningHours()
            for day in range(0, 7):
                day_hours = location["field_drive_thru_hours"][day]
                if not day_hours:
                    continue

                open_time = day_hours.get("starthours")
                close_time = day_hours.get("endhours")
                if not open_time:
                    continue
                if not close_time:
                    continue

                oh.add_range(
                    day=DAYS[day],
                    open_time=f"{open_time}",
                    close_time=f"{close_time}",
                    time_format="%H%M",
                )
            item["extras"]["opening_hours:drive_through"] = oh.as_opening_hours()

        yield item
