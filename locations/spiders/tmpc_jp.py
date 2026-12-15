import chompjs

from locations.categories import Categories, apply_category
from locations.json_blob_spider import JSONBlobSpider


class TmpcJPSpider(JSONBlobSpider):
    name = "tmpc_jp"
    item_attributes = {"operator": "公益財団法人東京都道路整備保全公社"}
    start_urls = ["https://www.tmpc.or.jp/04_parking/tabid753.html?cl=search&cmid=739"]

    def extract_json(self, response):
        script = response.xpath('//script[contains(., "var markerData =")]/text()').get()
        return chompjs.parse_js_object(script.split("var markerData =", 1)[1])

    def post_process_item(self, item, response, feature):
        item["ref"] = feature["pdid"]
        apply_category(Categories.MOTORCYCLE_PARKING if "オートバイ" in item["name"] else Categories.PARKING, item)
        yield item
