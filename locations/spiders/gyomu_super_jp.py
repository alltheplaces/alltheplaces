import re
import unicodedata
from urllib.parse import parse_qs, urlparse

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import DAYS, OpeningHours
from locations.items import Feature

HOURS_RE = re.compile(r"^(\d{1,2}:\d{2})[~〜-](\d{1,2}:\d{2})$")
POSTCODE_RE = re.compile(r"^〒(\d{3}-?\d{4})\s*")


class GyomuSuperJPSpider(Spider):
    name = "gyomu_super_jp"
    start_urls = ["https://www.gyomusuper.jp/shop/index.php"]
    item_attributes = {"brand": "業務スーパー", "brand_wikidata": "Q105687460"}

    def parse(self, response: Response):
        prefecture_links = set(response.xpath('//a[contains(@href, "list.php?pref_id=")]/@href').getall())
        for href in prefecture_links:
            yield response.follow(href, callback=self.parse_store_list)

    def parse_store_list(self, response: Response):
        store_links = set(response.xpath('//a[contains(@href, "detail.php?sh_id=")]/@href').getall())
        for href in store_links:
            yield response.follow(href, callback=self.parse_store)

    def parse_store(self, response: Response):
        name = response.xpath("//title/text()").get().split(" - ", 1)[0].strip()
        item = Feature()
        item["ref"] = parse_qs(urlparse(response.url).query)["sh_id"][0]
        item["website"] = response.url
        item["branch"] = name.removeprefix("業務スーパー").strip()
        if "ユーパレット" in name:
            item["brand"] = "ユーパレット"
            item.pop("brand_wikidata", None)
            item["branch"] = item["branch"].removeprefix("ユーパレット").strip()

        map_src = response.xpath('//iframe[contains(@src, "maps/embed")]/@src').get()
        if map_src and (center := parse_qs(urlparse(map_src).query).get("center")):
            item["lat"], item["lon"] = center[0].split(",", 1)

        address_nodes = response.xpath(
            '//div[@id="shop_list"]/div[p[@class="shop_info_midashi" and normalize-space()="住所"]]/p[2]'
            "//text()[not(ancestor::rt or ancestor::rp)]"
        ).getall()
        address = unicodedata.normalize("NFKC", "".join(address_nodes)).strip()
        if match := POSTCODE_RE.match(address):
            item["postcode"] = match.group(1)
            address = address[match.end() :]
        item["addr_full"] = address

        if phone := response.xpath('//a[starts-with(@href, "tel:")]/@href').get():
            item["phone"] = phone.removeprefix("tel:")

        hours_text = unicodedata.normalize(
            "NFKC",
            "".join(
                response.xpath(
                    '//div[@id="openday"]/p[@class="shop_info_midashi" and normalize-space()="営業時間"]'
                    "/following-sibling::p[1]//text()"
                ).getall()
            ),
        ).strip()
        if match := HOURS_RE.match(hours_text):
            hours = OpeningHours()
            hours.add_days_range(DAYS, match.group(1), match.group(2))
            item["opening_hours"] = hours

        apply_category(Categories.SHOP_SUPERMARKET, item)
        yield item
