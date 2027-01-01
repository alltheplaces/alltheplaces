import json

import chompjs
from scrapy import Selector, Spider

from locations.categories import Categories, apply_category
from locations.hours import DAYS_CN, OpeningHours
from locations.items import Feature
from locations.spiders.mazda_jp import MAZDA_SHARED_ATTRIBUTES


class MazdaTWSpider(Spider):
    name = "mazda_tw"
    item_attributes = {**MAZDA_SHARED_ATTRIBUTES, "name": "Mazda"}
    start_urls = ["https://www.mazda.com.tw/service-site/showroom/"]

    def parse(self, response):
        script = response.xpath("//script[contains(., '\"faqs\"')]/text()").get()
        props = chompjs.parse_js_object(script)["props"]
        pagination = props["pagination"]
        if pagination["current"] < pagination["total"]:
            yield response.follow(f"?page={pagination['current'] + 1}")

        for faq in props["faqs"]:
            details = Selector(text=json.loads('"' + faq["content"] + '"'))
            item = Feature(ref=faq["title"], branch=faq["title"], website=self.start_urls[0])
            item["operator"] = details.xpath('substring-before(//strong, "服務電話")').get()
            item["addr_full"] = details.xpath('substring-after(//p[contains(., "地址")], "：")').get()
            item["phone"] = details.xpath('substring-after(//p[contains(., "聯絡電話")], "：")').get()

            text = details.xpath('string(//p[contains(., "營業時間")])').re_first("營業時間[:：](.+)")
            hours = text.replace("至", "-星期") if "星期" in text else f"Daily {text}"
            item["opening_hours"] = OpeningHours()
            item["opening_hours"].add_ranges_from_string(hours.replace("~", "-"), days=DAYS_CN)
            apply_category(Categories.SHOP_CAR, item)
            yield item
