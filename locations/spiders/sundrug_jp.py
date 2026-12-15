import re
import unicodedata
from typing import Iterable

from scrapy import Request
from scrapy.http import Response

from locations.categories import Categories, Extras, Sells, apply_category, apply_yes_no
from locations.hours import OpeningHours
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class SundrugJPSpider(StructuredDataSpider):
    name = "sundrug_jp"
    item_attributes = {"brand": "サンドラッグ", "brand_wikidata": "Q11305867", "name": "サンドラッグ"}
    allowed_domains = ["sundrug-online.com"]
    start_urls = ["https://sundrug-online.com/tools/locations/directory"]
    custom_settings = {
        "COOKIES_ENABLED": False,
        "CONCURRENT_REQUESTS": 4,
        "DEFAULT_REQUEST_HEADERS": {"Accept-Language": "ja"},
    }
    search_for_facebook = False
    search_for_twitter = False
    search_for_email = False

    def parse(self, response: Response) -> Iterable[Request]:
        for href in response.xpath('//a[contains(@href, "/tools/locations/regions/")]/@href').getall():
            yield response.follow(href, callback=self.parse_region)

    def parse_region(self, response: Response) -> Iterable[Request]:
        seen: set[str] = set()
        for href in response.xpath('//a[contains(@href, "/blogs/search-store/")]/@href').getall():
            if match := re.search(r"/blogs/search-store/([^/?#]+)", href):
                store_id = match.group(1)
                if store_id not in seen:
                    seen.add(store_id)
                    yield Request(
                        f"https://sundrug-online.com/tools/locations/locations/{store_id}",
                        callback=self.parse_sd,
                    )

    def post_process_item(self, item: Feature, response: Response, ld_data: dict) -> Iterable[Feature]:
        item["ref"] = response.url.rstrip("/").rsplit("/", 1)[-1]
        item["branch"] = item.pop("name", None)
        item["website"] = response.url
        item["country"] = "JP"
        item.pop("email", None)
        if street := item.get("street_address"):
            item["street_address"] = (
                re.sub(r"\s+", " ", unicodedata.normalize("NFKC", street)).strip().rstrip(",").strip()
            )

        tags = {t.strip() for t in response.xpath('//p[@class="tag-item-title"]/text()').getall() if t.strip()}

        apply_category(Categories.SHOP_CHEMIST, item)
        if "調剤受付" in tags:
            apply_category(Categories.PHARMACY, item)
            item["extras"]["dispensing"] = "yes"
            hours = item.get("opening_hours")
            if isinstance(hours, OpeningHours):
                item["extras"]["opening_hours:pharmacy"] = hours.as_opening_hours()
            elif isinstance(hours, str) and hours:
                item["extras"]["opening_hours:pharmacy"] = hours

        apply_yes_no(Extras.COPYING, item, "コピー" in tags)
        apply_yes_no(Extras.DELIVERY, item, bool({"宅配", "薬剤師のご自宅訪問（在宅）"} & tags))
        apply_yes_no(Extras.ATM, item, "ATM" in tags)
        apply_yes_no(Sells.ALCOHOL, item, "お酒" in tags)

        yield item
