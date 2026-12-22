import re
from typing import Any

from scrapy.http import Response
from scrapy.linkextractors import LinkExtractor
from scrapy.spiders import CrawlSpider, Rule

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.hours import DAYS, OpeningHours
from locations.items import Feature


class TheFujiJPSpider(CrawlSpider):
    name = "the_fuji_jp"
    item_attributes = {"operator": "フジ"}
    start_urls = ["https://www.the-fuji.com/store/"]
    rules = [
        Rule(LinkExtractor(allow=r"/store/[a-z]+$")),
        Rule(LinkExtractor(allow=r"/store/shop/[a-z]+/[\w-]+\.php$"), callback="parse_store"),
    ]
    # Shopping centres, farmers' markets and a clothes shop are also listed under other names.
    BRANDS = {
        "フジグラン": ("フジ", "Q8963035"),
        "フジ": ("フジ", "Q8963035"),
        "マックスバリュ": ("マックスバリュ", "Q11340427"),
        "マルナカ": ("マルナカ", "Q11341399"),
        "ザ・ビッグ": ("ザ・ビッグ", "Q11306676"),
    }

    def parse_store(self, response: Response, **kwargs: Any) -> Any:
        title = response.xpath("//h1/span/text()").get().strip()
        name = next((name for name in self.BRANDS if title.startswith(name)), None)
        if not name:
            return

        data = {
            row.xpath("normalize-space()").get(): row.xpath("normalize-space(./following-sibling::dd[1])").get()
            for row in response.xpath('//dl[@class="shop_data"]/dt')
        }
        item = Feature()
        item["ref"] = item["website"] = response.url
        item["name"] = name
        item["branch"] = title.removeprefix(name).strip()
        item["brand"], item["brand_wikidata"] = self.BRANDS[name]
        item["postcode"], item["addr_full"] = data["住所"].removeprefix("〒").split(maxsplit=1)
        item["phone"] = data["電話番号"]
        # Google centres place embeds about 0.0025749 degrees west of the pin. The other embeds are off by varying amounts.
        if coords := re.search(r"pb=!1m18!.*?!2d(\d+\.\d{8,})!3d([\d.]+)", response.text):
            item["lon"], item["lat"] = float(coords.group(1)) + 0.0025749, coords.group(2)

        # The food floor comes first, followed by other floors and the medicine counter.
        item["opening_hours"] = OpeningHours()
        if data["営業時間"].startswith("24時間営業"):
            item["opening_hours"].add_days_range(DAYS, "00:00", "23:59")
        elif hours := re.search(r"(\d+:\d+)～(\d+:\d+)", data["営業時間"]):
            item["opening_hours"].add_days_range(DAYS, *hours.groups())

        services = " ".join(response.xpath('//ul[contains(@class, "list_style02")]//img/@src').getall())
        apply_yes_no(Extras.WIFI, item, "img_wifi" in services)
        apply_yes_no(Extras.BABY_CHANGING_TABLE, item, "img_babyroom" in services)
        apply_yes_no(Extras.DELIVERY, item, "img_delivery" in services)
        apply_yes_no(Extras.DUTY_FREE, item, "img_taxfree" in services)
        apply_yes_no(Extras.COPYING, item, "img_multicopy" in services)
        apply_yes_no(Extras.ATM, item, "atm" in services)
        apply_yes_no(Extras.PARKING, item, "台" in data.get("駐車場", ""))

        apply_category(Categories.SHOP_SUPERMARKET, item)
        yield item
