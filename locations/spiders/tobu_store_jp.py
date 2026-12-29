import re
import unicodedata

from scrapy.linkextractors import LinkExtractor
from scrapy.spiders import CrawlSpider, Rule

from locations.categories import Categories, apply_category
from locations.hours import DAYS, OpeningHours
from locations.items import Feature


class TobuStoreJPSpider(CrawlSpider):
    name = "tobu_store_jp"
    item_attributes = {"brand": "東武ストア", "brand_wikidata": "Q11527478"}
    start_urls = ["https://www.tobustore.co.jp/index.php/shop"]
    rules = [Rule(LinkExtractor(allow=r"/shop/detail/\d+$"), callback="parse_store")]

    def parse_store(self, response):
        item = Feature()
        item["ref"] = response.url.rsplit("/", 1)[1]
        item["website"] = response.url
        item["branch"] = response.xpath("//title/text()").get().split("|")[1]
        item["addr_full"] = response.xpath('//dt[text()="住所"]/following-sibling::dd[1]/text()').get()
        item["phone"] = response.xpath('//dt[text()="電話番号"]/following-sibling::dd[1]/text()').get()
        item["lat"], item["lon"] = re.search(
            r"maps/embed/v1/place\?key=[^&]+&q=([-\d.]+),([-\d.]+)", response.text
        ).groups()

        # e.g. "あさ9時～よる10時", "あさ7時～深夜1時", "あさ9時30分～よる12時" or "24時間営業"
        hours = unicodedata.normalize(
            "NFKC", response.xpath('//dt[text()="営業時間"]/following-sibling::dd[1]/text()').get()
        )
        item["opening_hours"] = OpeningHours()
        if "24時間営業" in hours:
            item["opening_hours"].add_days_range(DAYS, "00:00", "23:59")
        elif m := re.search(r"あさ(\d+)時(?:(\d+)分)?~(よる|深夜)(\d+)時(?:(\d+)分)?", hours.replace(" ", "")):
            open_hour, open_minute, period, close_hour, close_minute = m.groups()
            close_hour = int(close_hour) + (12 if period == "よる" else 0)
            item["opening_hours"].add_days_range(
                DAYS, f"{open_hour}:{open_minute or '00'}", f"{close_hour}:{close_minute or '00'}"
            )

        apply_category(Categories.SHOP_SUPERMARKET, item)

        yield item
