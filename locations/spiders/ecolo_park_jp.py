import re

from scrapy.http import Response
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, Extras, PaymentMethods, apply_category, apply_yes_no
from locations.hours import DAYS, OpeningHours
from locations.items import Feature


class EcoloParkJPSpider(SitemapSpider):
    name = "ecolo_park_jp"
    item_attributes = {
        "brand": "ECOLO PARK",
        "brand_wikidata": "Q120750951",
        "name": "エコロパーク",
        "operator": "エコロシティ",
        "operator_wikidata": "Q120750922",
    }
    sitemap_urls = ["https://service.ecolocity.co.jp/sitemap.xml"]
    sitemap_follow = [r"/park_coin-parking-sitemap\d*\.xml$"]
    sitemap_rules = [(r"/park/coin-parking/\d+/$", "parse")]

    def parse(self, response: Response, **kwargs):
        item = Feature()
        item["ref"] = response.url.rstrip("/").rsplit("/", 1)[1]
        item["website"] = response.url
        item["branch"] = response.xpath("//h1/text()").get().removeprefix("エコロパーク").strip()
        address = response.xpath('normalize-space(//p[@class="p-coin-parking-detail__address"])').get()
        item["postcode"], item["addr_full"] = address.removeprefix("〒").split(" ", 1)

        info = {
            row.xpath("normalize-space(th)").get(): row.xpath("normalize-space(td/text())").get()
            for row in response.xpath('//table[@class="c-table -wide"]//tr')
        }
        # Lots for several vehicle types list each one, cars first ("車：22台、自転車：44台", one line per type for payments)
        item["extras"]["capacity"] = re.search(r"(\d+)台", info["台数"]).group(1)
        if info["入出庫可能時間"] == "24時間入出庫可":
            item["opening_hours"] = OpeningHours()
            item["opening_hours"].add_days_range(DAYS, "00:00", "23:59")
        payments = info["支払方法"]
        apply_yes_no(PaymentMethods.CASH, item, "現金" in payments)
        apply_yes_no(PaymentMethods.CREDIT_CARDS, item, "クレジットカード" in payments)
        apply_yes_no(Extras.FEE, item, True)

        if response.xpath('//li[@class="-car"]'):
            apply_category(Categories.PARKING, item)
        elif response.xpath('//li[@class="-motorcycle"]'):
            apply_category(Categories.MOTORCYCLE_PARKING, item)
        else:
            apply_category(Categories.BICYCLE_PARKING, item)

        yield item
