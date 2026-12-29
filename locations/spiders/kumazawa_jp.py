import re

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import DAYS, OpeningHours
from locations.items import Feature


class KumazawaJPSpider(Spider):
    name = "kumazawa_jp"
    start_urls = ["https://www.kumabook.com/shop/"]

    def parse(self, response: Response):
        for url in response.xpath('//a[re:test(@href, "/shop/[^/]+/$")]/@href').getall():
            yield response.follow(url, self.parse_shop)

    def parse_shop(self, response: Response):
        name = response.css("h1.entry-title::text").get().strip()
        if "閉店" in name:
            return
        rows = {
            row.xpath("normalize-space(th)").get(): row.xpath("td") for row in response.css("table.table-detail tr")
        }

        item = Feature()
        item["ref"] = item["website"] = response.url
        # The same company also runs shops under other names (ACADEMIA, いけだ書店 and others).
        if name.startswith("くまざわ書店"):
            item["brand"], item["brand_wikidata"] = "くまざわ書店", "Q11265517"
            item["branch"] = name.removeprefix("くまざわ書店").strip()
        else:
            item["name"] = name

        postcode, *address = rows["所在地"].xpath("text()[normalize-space()]").getall()
        item["postcode"] = postcode.strip().removeprefix("〒")
        item["addr_full"] = " ".join(address)
        item["phone"] = rows["電話番号"].css("strong::text").get()

        # Only a single daily range is parsed. Other pages list weekday and weekend hours in free text.
        hours = rows["営業時間"].xpath("normalize-space()").get().translate(str.maketrans("：～〜", ":--"))
        if m := re.fullmatch(r"(\d{1,2}:\d\d) ?- ?(\d{1,2}:\d\d)", hours):
            item["opening_hours"] = OpeningHours()
            item["opening_hours"].add_days_range(DAYS, *m.groups())

        if "パペリ" in name or "paperie" in name:
            apply_category(Categories.SHOP_STATIONERY, item)
        else:
            apply_category(Categories.SHOP_BOOKS, item)
        yield item
