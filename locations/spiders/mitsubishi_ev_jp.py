import json

from locations.categories import Categories, apply_category
from locations.hours import DAYS_JP, OpeningHours
from locations.json_blob_spider import JSONBlobSpider


class MitsubishiEvJPSpider(JSONBlobSpider):
    name = "mitsubishi_ev_jp"
    start_urls = [f"https://ev-support.mitsubishi-motors.co.jp/ev_map/component/json/{i}.json" for i in range(1, 7)]

    def extract_json(self, response):
        return json.loads(response.body.decode("cp932"))

    def post_process_item(self, item, response, feature):
        item["ref"] = feature["spot_id"]
        # This contact is shared by thousands of unrelated sites across all 47 prefectures.
        if feature["tel"] == "050-2030-5701":
            item.pop("phone")
        item["extras"]["capacity"] = feature["rapid"] + feature["standard"]
        item["opening_hours"] = OpeningHours()
        start, end = feature["wk_start"], feature["wk_end"]
        # The locator uses an empty morning start for closed days and midnight to midnight for 24 hours.
        for day in "月火水木金土日":
            if not feature[f"wk_{day}曜AM開始時間"]:
                item["opening_hours"].set_closed(DAYS_JP[day])
            else:
                item["opening_hours"].add_range(DAYS_JP[day], start, "24:00" if start == end else end)
        apply_category(Categories.CHARGING_STATION, item)
        yield item
