from typing import AsyncIterator, Iterable

from scrapy.http import JsonRequest, Request, TextResponse

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.geo import country_iseadgg_centroids
from locations.hours import DAYS_3_LETTERS, OpeningHours
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider
from locations.pipelines.address_clean_up import clean_address


class CreditUnionUSSpider(JSONBlobSpider):
    name = "credit_union_us"
    api_url = "https://locationapi.wave2.io/api/client/getlocations"
    client_url = "https://coop.wave2.io/"
    locations_key = "Features"
    custom_settings = {"DOWNLOAD_TIMEOUT": 180}

    async def start(self) -> AsyncIterator[Request]:
        for lat, lon in country_iseadgg_centroids("US", 24):
            yield JsonRequest(
                url=self.api_url,
                data={
                    "Latitude": lat,
                    "Longitude": lon,
                    "Address": "",
                    "City": "",
                    "State": "",
                    "Zipcode": "",
                    "Country": "",
                    "Action": "textsearch",
                    "ActionCategory": "web",
                    "Filters": "ATMSF,ATMDP,ESC,",
                },
                # Filter labels
                # ATMSF: Surcharge-Free ATMs
                # ATMDP: Deposit-Taking ATMs
                # ESC: Shared Branches
                headers={"referer": self.client_url},
            )

    def pre_process_data(self, feature: dict) -> None:
        feature.update(feature.pop("Properties", {}))

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        item["ref"] = feature["LocationId"]
        item["name"] = clean_address(item["name"])
        item["street_address"] = item.pop("addr_full", None)
        item["postcode"] = feature.get("Postalcode")
        item["extras"]["fax"] = feature.get("Fax")
        # For overseas locations the State column is a query artefact, not a real state
        if item.get("country") != "US":
            item["state"] = None

        item["opening_hours"] = OpeningHours()
        for day in DAYS_3_LETTERS:
            open_time = feature.get("{}Open".format(day))
            close_time = feature.get("{}Close".format(day))
            if open_time and open_time != "Closed":
                item["opening_hours"].add_range(day, open_time, close_time, "%I:%M %p")

        location_features = feature.get("LocationFeatures") or {}

        if feature.get("LocationCategory") == "BRANCH":
            apply_category(Categories.BANK, item)
        elif feature.get("LocationCategory") == "ATM":
            apply_category(Categories.ATM, item)
            apply_yes_no(Extras.CASH_IN, item, "AcceptCash" in location_features)
            apply_yes_no(
                "cheque_in", item, "AcceptDeposit" in location_features and "AcceptCash" not in location_features
            )

            if "TwentyFourHours" in location_features:
                item["opening_hours"] = "24/7"

        yield item
