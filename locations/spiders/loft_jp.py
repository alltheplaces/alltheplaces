import re
import unicodedata
from typing import Any

from scrapy.http import Response
from scrapy.linkextractors import LinkExtractor
from scrapy.spiders import CrawlSpider, Rule

from locations.categories import Categories, apply_category
from locations.google_url import extract_google_position
from locations.hours import DAYS, OpeningHours
from locations.items import Feature


class LoftJPSpider(CrawlSpider):
    name = "loft_jp"
    item_attributes = {"brand": "ロフト", "brand_wikidata": "Q5358428"}
    start_urls = ["https://www.loft.co.jp/shop_list/"]
    rules = [Rule(LinkExtractor(restrict_xpaths='//p[@class="shop-name"]'), callback="parse_store")]

    def parse_store(self, response: Response, **kwargs: Any) -> Any:
        name = response.xpath('//div[@class="storeInfo"]//h2/text()').get()
        # MoMA Design Store is another brand run by the same company.
        if name.startswith("MoMA"):
            return
        info = response.xpath('//div[@class="storeInfo"]//div[@class="grad-item"]')
        item = Feature()
        item["ref"] = item["website"] = response.url
        item["branch"] = re.sub(r"^(コスメ)?ロフト|ロフト$|店$", "", name)
        item["phone"] = info.xpath('.//span[@class="pc-Phone"]/text()').get().split("（")[0]
        item["postcode"] = info.xpath('./p[starts-with(., "〒")]/text()').get().removeprefix("〒")
        item["addr_full"] = info.xpath('./p[starts-with(., "〒")]/following-sibling::p[1]/text()').get()
        extract_google_position(item, response)

        # Only hours that are the same on every day. The rest is free text.
        hours = unicodedata.normalize("NFKC", info.xpath("./p[1]/text()").get())
        if rule := re.fullmatch(
            r"(?:午前)?(\d+)[時:](\d*)分?[~〜](午後)?(\d+)[時:](\d*)分?", re.sub(r"\s|■|営業時間:?", "", hours)
        ):
            open_hour, open_minute, pm, close_hour, close_minute = rule.groups()
            item["opening_hours"] = OpeningHours()
            item["opening_hours"].add_days_range(
                DAYS,
                f"{open_hour}:{open_minute or '00'}",
                f"{int(close_hour) + (12 if pm else 0)}:{close_minute or '00'}",
            )

        if "コスメロフト" in name:
            item["name"] = "コスメロフト"
            apply_category(Categories.SHOP_COSMETICS, item)
        else:
            apply_category(Categories.SHOP_VARIETY_STORE, item)
        yield item
