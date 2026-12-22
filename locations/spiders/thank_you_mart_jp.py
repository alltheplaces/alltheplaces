import re

from scrapy import Spider

from locations.hours import DAYS, OpeningHours
from locations.items import Feature


class ThankYouMartJPSpider(Spider):
    name = "thank_you_mart_jp"
    item_attributes = {"brand_wikidata": "Q11305509"}
    start_urls = ["https://thankyoumart.jp/pages/shop-list"]

    def parse(self, response):
        for shop in response.css("div.shop_info"):
            hours = " ".join(shop.css("p.shop_hour::text").getall())
            # A Kumamoto store has been closed since the 2016 earthquake
            if "営業停止" in hours:
                continue
            item = Feature()
            item["website"] = response.urljoin(shop.css("a.shop_info_detaillink::attr(href)").get())
            item["ref"] = item["website"].strip("/").rsplit("/", 1)[1]
            item["branch"] = shop.css("h2.shop_info_heading::text").getall()[1]
            item["addr_full"] = shop.css("p.shop_address::text").get()
            item["state"] = shop.attrib["data-prefecture"]
            if len(times := re.findall(r"\d{1,2}:\d\d", hours)) == 2:
                item["opening_hours"] = OpeningHours()
                item["opening_hours"].add_days_range(DAYS, *times)
            yield item
