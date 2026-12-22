import re
import unicodedata
from collections import defaultdict
from typing import Iterable

from scrapy import Request
from scrapy.http import Response

from locations.categories import Categories, Extras, Sells, apply_category, apply_yes_no
from locations.hours import OpeningHours
from locations.items import Feature
from locations.linked_data_parser import LinkedDataParser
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

    @staticmethod
    def _normalize_address(address: str) -> str:
        text = unicodedata.normalize("NFKC", address)
        return re.sub(r"[\s\-−‐–—ー]", "", text)

    @staticmethod
    def _branch_stem(title: str) -> str:
        for suffix in ("調剤薬局", "薬局", "店"):
            if title.endswith(suffix):
                return title[: -len(suffix)].strip()
        return title.strip()

    def parse(self, response: Response) -> Iterable[Request]:
        for href in response.xpath('//a[contains(@href, "/tools/locations/regions/")]/@href').getall():
            yield response.follow(href, callback=self.parse_region)

    def parse_region(self, response: Response) -> Iterable[Request]:
        seen: set[str] = set()
        by_address: dict[str, list[tuple[str, str]]] = defaultdict(list)
        ungrouped: list[str] = []

        for card in response.xpath('//a[contains(@href, "/blogs/search-store/")]'):
            href = card.xpath("@href").get() or ""
            match = re.search(r"/blogs/search-store/([^/?#]+)", href)
            if not match:
                continue
            store_id = match.group(1)
            if store_id in seen:
                continue
            seen.add(store_id)

            title = (card.xpath('.//h3[@class="locations-gallery-item-title"]/text()').get() or "").strip()
            address = (card.xpath('.//p[@class="locations-gallery-item-address"]/text()').get() or "").strip()
            norm_addr = self._normalize_address(address)
            if norm_addr:
                by_address[norm_addr].append((store_id, title))
            else:
                ungrouped.append(store_id)

        for store_id in ungrouped:
            yield Request(
                f"https://sundrug-online.com/tools/locations/locations/{store_id}",
                callback=self.parse_sd,
            )

        for entries in by_address.values():
            pharmacies = [(sid, title) for sid, title in entries if "薬局" in title]
            chemists = [(sid, title) for sid, title in entries if "薬局" not in title]

            remaining_pharmacies = list(pharmacies)
            for chemist_id, chemist_title in chemists:
                paired_pharmacy_id: str | None = None
                if remaining_pharmacies:
                    chemist_stem = self._branch_stem(chemist_title)
                    match_idx = next(
                        (
                            idx
                            for idx, (_, p_title) in enumerate(remaining_pharmacies)
                            if self._branch_stem(p_title) == chemist_stem
                        ),
                        0,
                    )
                    paired_pharmacy_id, _ = remaining_pharmacies.pop(match_idx)

                meta = {"pharmacy_id": paired_pharmacy_id} if paired_pharmacy_id else None
                yield Request(
                    f"https://sundrug-online.com/tools/locations/locations/{chemist_id}",
                    callback=self.parse_sd,
                    meta=meta,
                )

            for pharmacy_id, _ in remaining_pharmacies:
                yield Request(
                    f"https://sundrug-online.com/tools/locations/locations/{pharmacy_id}",
                    callback=self.parse_sd,
                )

    def post_process_item(self, item: Feature, response: Response, ld_data: dict) -> Iterable[Feature | Request]:
        item["ref"] = response.url.rstrip("/").rsplit("/", 1)[-1]
        if branch := item.pop("name", None):
            item["branch"] = branch.strip()
        item["website"] = response.url
        item["country"] = "JP"
        item.pop("email", None)
        if street := item.get("street_address"):
            item["street_address"] = (
                re.sub(r"\s+", " ", unicodedata.normalize("NFKC", street)).strip().rstrip(",").strip()
            )

        tags = {t.strip() for t in response.xpath('//p[@class="tag-item-title"]/text()').getall() if t.strip()}
        branch_name = item.get("branch") or ""
        is_standalone_pharmacy = "薬局" in branch_name and not any(t.startswith("ドラッグストア") for t in tags)

        if is_standalone_pharmacy:
            apply_category(Categories.PHARMACY, item)
            item["extras"]["dispensing"] = "yes"
        else:
            apply_category(Categories.SHOP_CHEMIST, item)
            if "調剤受付" in tags:
                apply_category(Categories.PHARMACY, item)
                item["extras"]["dispensing"] = "yes"
                if not response.meta.get("pharmacy_id"):
                    hours = item.get("opening_hours")
                    if isinstance(hours, OpeningHours):
                        item["extras"]["opening_hours:pharmacy"] = hours.as_opening_hours()
                    elif isinstance(hours, str) and hours:
                        item["extras"]["opening_hours:pharmacy"] = hours

        apply_yes_no(Extras.COPYING, item, "コピー" in tags)
        apply_yes_no(Extras.DELIVERY, item, bool({"宅配", "薬剤師のご自宅訪問（在宅）"} & tags))
        apply_yes_no(Extras.ATM, item, "ATM" in tags)
        apply_yes_no(Sells.ALCOHOL, item, "お酒" in tags)

        if pharmacy_id := response.meta.get("pharmacy_id"):
            yield Request(
                f"https://sundrug-online.com/tools/locations/locations/{pharmacy_id}",
                callback=self.parse_pharmacy,
                cb_kwargs={"item": item},
                errback=self._pharmacy_errback,
            )
        else:
            yield item

    def parse_pharmacy(self, response: Response, item: Feature) -> Iterable[Feature]:
        apply_category(Categories.PHARMACY, item)
        item["extras"]["dispensing"] = "yes"
        item["extras"]["website:pharmacy"] = response.url

        if ld_data := LinkedDataParser.find_linked_data(response, "LocalBusiness"):
            pharmacy_item = LinkedDataParser.parse_ld(ld_data)
            hours = pharmacy_item.get("opening_hours")
            if isinstance(hours, OpeningHours):
                if oh_str := hours.as_opening_hours():
                    item["extras"]["opening_hours:pharmacy"] = oh_str
            elif isinstance(hours, str) and hours:
                item["extras"]["opening_hours:pharmacy"] = hours

            if tel := pharmacy_item.get("phone"):
                tel_clean = unicodedata.normalize("NFKC", tel).strip()
                if tel_clean.startswith("0"):
                    tel_clean = f"+81 {tel_clean.removeprefix('0')}"
                if tel_clean != item.get("phone"):
                    item["extras"]["phone:pharmacy"] = tel_clean

        tags = {t.strip() for t in response.xpath('//p[@class="tag-item-title"]/text()').getall() if t.strip()}
        if {"宅配", "薬剤師のご自宅訪問（在宅）"} & tags:
            apply_yes_no(Extras.DELIVERY, item, True)

        yield item

    def _pharmacy_errback(self, failure) -> Iterable[Feature]:
        yield failure.request.cb_kwargs["item"]
