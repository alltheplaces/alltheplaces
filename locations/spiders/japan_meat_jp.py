import re
import unicodedata

from scrapy.http import Response
from scrapy.linkextractors import LinkExtractor
from scrapy.spiders import CrawlSpider, Rule

from locations.categories import Categories, apply_category
from locations.hours import DAYS, OpeningHours
from locations.items import Feature


class JapanMeatJPSpider(CrawlSpider):
    name = "japan_meat_jp"
    start_urls = ["https://japanmeat.co.jp/shop/index.html"]
    rules = [
        Rule(LinkExtractor(allow=r"/shop/index_\w+\.html$")),
        # jms: ジャパンミート生鮮館, jmo: ジャパンミート卸売市場, jmm: 漫遊亭 restaurants
        Rule(LinkExtractor(allow=r"/shop/jm[som]-\w+\.html$"), callback="parse_store"),
    ]

    def parse_store(self, response: Response):
        title = response.xpath("//h2/text()").get() or response.xpath('//nav[@class="breadcrumb"]/text()').getall()[-1]
        title = unicodedata.normalize("NFKC", title).lstrip(">").strip()
        text = unicodedata.normalize(
            "NFKC", " ".join(response.xpath('//div[contains(@class, "container_left")]//text()').getall())
        )

        item = Feature()
        item["ref"] = item["website"] = response.url
        item["branch"] = re.sub(r"\s*\(.*\)$", "", title).split()[-1]
        item["postcode"], item["addr_full"] = re.search(r"〒\s*(\d{3}-\d{4})\s*(.+?)\s*TEL", text).groups()
        item["phone"] = re.search(r"TEL\.\s*([\d-]+)", text).group(1)
        if coords := re.search(r"!2d([\d.]+)!3d([\d.]+)", response.text):
            item["lon"], item["lat"] = coords.groups()

        hours = re.sub(r"(\d+)時(\d+)分", r"\1:\2", text.split("〒")[0]).replace("〜", "~")
        times = re.findall(r"(\d+:\d+)~(\d+:\d+)", hours)
        item["opening_hours"] = OpeningHours()
        if len(times) == 1:
            item["opening_hours"].add_days_range(DAYS, *times[0])
        elif len(times) == 2:
            # Weekday hours come first, then weekends and holidays, or Sundays only
            split = 6 if "日曜" in hours else 5
            item["opening_hours"].add_days_range(DAYS[:split], *times[0])
            item["opening_hours"].add_days_range(DAYS[split:], *times[1])

        if "/jmm-" in response.url:
            item["brand"] = "漫遊亭"
            item["name"] = title.split()[0]
            apply_category(Categories.RESTAURANT, item)
        else:
            item["brand"] = "ジャパンミート"
            item["brand_wikidata"] = "Q11310015"
            item["name"] = "ジャパンミート生鮮館" if "/jms-" in response.url else "ジャパンミート卸売市場"
            apply_category(Categories.SHOP_SUPERMARKET, item)

        yield item
