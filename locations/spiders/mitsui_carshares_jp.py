import re
from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider


class MitsuiCarsharesJPSpider(JSONBlobSpider):
    name = "mitsui_carshares_jp"
    item_attributes = {"brand": "三井のカーシェアーズ", "brand_wikidata": "Q135297771"}
    start_urls = ["https://www.carshares.jp/st_search/station_map.json"]

    def pre_process_data(self, feature: dict) -> None:
        for key in list(feature):
            feature[key.removeprefix("station_").removesuffix("_x").removesuffix("_y")] = feature.pop(key)

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        # Names include a note on whether a bicycle can be left at the station, e.g. "（自転車可）" or "（自転車禁止）"
        item["branch"] = re.sub(r"（自転車[^）]*）", "", item.pop("name")).strip()
        item["postcode"], _, item["addr_full"] = feature["address"].removeprefix("〒").partition(" ")
        item["website"] = response.urljoin(feature["permalink"])
        apply_category(Categories.CAR_SHARING, item)
        yield item
