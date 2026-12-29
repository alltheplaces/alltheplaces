from locations.categories import Categories, Extras, PaymentMethods, apply_category, apply_yes_no
from locations.hours import DAYS, OpeningHours
from locations.json_blob_spider import JSONBlobSpider


class NpcParkingJPSpider(JSONBlobSpider):
    name = "npc_parking_jp"
    item_attributes = {"operator": "日本パーキング", "operator_wikidata": "Q11506782"}
    start_urls = ["https://parking.npc-npc.co.jp/api/parking/location.json?limit=10000&page=1"]
    locations_key = "parkings"

    def post_process_item(self, item, response, feature):
        item["name"] = feature["parking_name"]
        item["website"] = (
            f"https://parking.npc-npc.co.jp/p/{feature['prefecture_id']}/{feature['city_id']}/{feature['parking_code']}"
        )
        item["extras"]["capacity"] = feature["rental_cabins"]
        item["extras"]["capacity:disabled"] = feature["rental_cabins_for_disabilities"]
        # Each flag holds its Japanese label when it applies, otherwise null
        flags = feature["features"]
        if flags["f02"]:  # 24-hour entry and exit
            item["opening_hours"] = OpeningHours()
            item["opening_hours"].add_days_range(DAYS, "00:00", "23:59")
        apply_yes_no(PaymentMethods.CREDIT_CARDS, item, flags["f11"])
        apply_yes_no(PaymentMethods.ICSF, item, flags["f12"])  # E-money
        apply_yes_no(PaymentMethods.PAYPAY, item, flags["f13"])  # QR code
        apply_yes_no(PaymentMethods.APP, item, flags["f14"])  # Smartphone
        apply_yes_no(Extras.FEE, item, True)
        apply_category(Categories.PARKING, item)
        yield item
