from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.items import Feature
from locations.linked_data_parser import LinkedDataParser
from locations.storefinders.location_cloud import LocationCloudSpider


class OriginToshuSpider(LocationCloudSpider):
    name = "origin_toshu"
    api_endpoint = "https://shop.toshu.co.jp/toshu/api/proxy2/shop/list"
    website_formatter = "https://shop.toshu.co.jp/toshu/spot/detail?code={}"

    def parse_detail_page(self, response: Response, item: Feature, source_feature: dict) -> Iterable[Feature]:
        item["website"] = response.url
        # The page lists only the facilities a shop has.
        facilities = response.xpath('//*[@data-ct-column-code="00045"]//li/text()').getall()
        apply_yes_no(Extras.TAKEAWAY, item, "テイクアウト" in facilities)
        apply_yes_no(Extras.INDOOR_SEATING, item, "イートイン" in facilities)
        apply_yes_no(Extras.DELIVERY, item, "デリバリー" in facilities)
        apply_yes_no(Extras.PARKING, item, "駐車場" in facilities)
        apply_yes_no("socket:nema_1_15", item, "コンセント" in facilities)

        if ld_data := LinkedDataParser.find_linked_data(response, "LocalBusiness"):
            item["opening_hours"] = LinkedDataParser.parse_opening_hours(ld_data)
        yield item

    def post_process_feature(self, item: Feature, source_feature: dict, **kwargs) -> Iterable[Feature]:
        item["phone"] = source_feature["phone"]
        name = source_feature.get("name") or ""
        match source_feature["categories"][0]["name"]:
            case "キッチンオリジン":
                item["brand_wikidata"] = "Q92658990"
                item["branch"] = name.removeprefix("キッチンオリジン ") or None
                if ruby := source_feature.get("ruby"):
                    item["extras"]["branch:ja-Hira"] = ruby.removeprefix("きっちんおりじん ")
                apply_category(Categories.FAST_FOOD, item)
            case "れんげ食堂Toshu":
                item["brand_wikidata"] = "Q92662226"
                item["branch"] = name.removeprefix("れんげ食堂Toshu ") or None
                if ruby := source_feature.get("ruby"):
                    item["extras"]["branch:ja-Hira"] = ruby.removeprefix("れんげしょくどうとうしゅう ")
                apply_category(Categories.RESTAURANT, item)
            case "オリジンデリカ":
                item["brand"] = "オリジンデリカ"
                item["branch"] = name.removeprefix("オリジンデリカ ") or None
                if ruby := source_feature.get("ruby"):
                    item["extras"]["branch:ja-Hira"] = ruby.removeprefix("おりじんでりか ")
                apply_category(Categories.FAST_FOOD, item)
            case "オリジン弁当":
                item["brand_wikidata"] = "Q11292632"
                item["branch"] = name.removeprefix("オリジン弁当 ") or None
                if ruby := source_feature.get("ruby"):
                    item["extras"]["branch:ja-Hira"] = ruby.removeprefix("おりじんべんとう ")
                apply_category(Categories.FAST_FOOD, item)
            case _:
                item["brand"] = source_feature["categories"][0]["name"]
                item["branch"] = name or None
                if ruby := source_feature.get("ruby"):
                    item["extras"]["branch:ja-Hira"] = ruby
                apply_category(Categories.RESTAURANT, item)

        yield item
