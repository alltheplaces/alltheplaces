import re
from typing import Any, Iterable

from scrapy.http import Response
from scrapy.spiders import SitemapSpider

from locations.hours import DAYS, DAYS_JP, OpeningHours
from locations.items import Feature


class WhiteKyubinJPSpider(SitemapSpider):
    name = "white_kyubin_jp"
    item_attributes = {"brand": "ホワイト急便", "brand_wikidata": "Q117804791"}
    allowed_domains = ["www.white-ex.co.jp"]
    sitemap_urls = ["https://www.white-ex.co.jp/sitemap.xml"]
    sitemap_follow = ["/shop-sitemap"]
    sitemap_rules = [(r"/shop/[^/]+/$", "parse")]
    # Closed shops redirect to the home page
    custom_settings = {"REDIRECT_ENABLED": False}

    def parse(self, response: Response, **kwargs: Any) -> Iterable[Feature]:
        item = Feature()
        item["ref"] = item["website"] = response.url
        # "宮本\xa0店"
        item["branch"] = response.xpath("//h1/text()").get().replace("\xa0", "")
        # Postcode, address and directions on separate lines
        postcode, item["addr_full"] = response.xpath('//th[text()="住所"]/following-sibling::td/text()').getall()[:2]
        item["postcode"] = postcode.removeprefix("〒")
        item["phone"] = response.xpath('//th[text()="電話番号"]/following-sibling::td//text()').get()
        if coordinates := re.search(r"maps\?q=([\d.]+),([\d.]+)", response.text):
            item["lat"], item["lon"] = coordinates.groups()

        hours = response.xpath('normalize-space(//th[text()="営業時間"]/following-sibling::td)').get("")
        hours = hours.translate(str.maketrans("０１２３４５６７８９：", "0123456789:"))
        # Only hours that apply to every open day
        if time := re.fullmatch(r"(\d{1,2}:\d{2})\s*[～~〜-]\s*(\d{1,2}:\d{2})", hours):
            closed = response.xpath('normalize-space(//th[text()="定休日"]/following-sibling::td)').get("")
            # Only a plain list of weekdays and holidays, e.g. "日・祝" or "水曜日"
            tokens = re.split(r"[・、,\s]+", closed)
            if closed in ("なし", "無休", "年中無休"):
                closed_days = set()
            elif all(re.fullmatch(r"[月火水木金土日](曜日?)?|祝日?", token) for token in tokens):
                closed_days = {DAYS_JP[token[0]] for token in tokens if token[0] != "祝"}
            else:
                closed_days = None
            if closed_days is not None:
                item["opening_hours"] = OpeningHours()
                for day in DAYS:
                    if day in closed_days:
                        item["opening_hours"].set_closed(day)
                    else:
                        item["opening_hours"].add_range(day, *time.groups())
        yield item
