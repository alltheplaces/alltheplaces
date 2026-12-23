import re
from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider


class MitsuiCarsharesJPSpider(JSONBlobSpider):
    name = "mitsui_carshares_jp"
    item_attributes = {
        "brand": "三井のカーシェアーズ",
        "brand_wikidata": "Q135297771",
        "name": "三井のカーシェアーズ",
    }
    start_urls = ["https://www.carshares.jp/st_search/station_map.json"]

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        item["ref"] = feature["station_id"]
        # Names carry a note on whether a bicycle can be left in the car's bay, e.g. "（自転車可）".
        item["branch"] = re.sub(r"（自転車[^）]*）", "", feature["station_name"])
        postcode, item["state"], item["city"], item["street_address"] = (
            feature["station_address"].removeprefix("〒").split(" ", 3)
        )
        item["postcode"] = f"{postcode[:3]}-{postcode[3:]}"
        item["lat"] = feature["station_lat_y"]
        item["lon"] = feature["station_lon_x"]
        item["website"] = response.urljoin(feature["permalink"])
        apply_category(Categories.CAR_SHARING, item)
        yield item
