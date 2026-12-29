from typing import Iterable

from scrapy import Request
from scrapy.http import Response

from locations.categories import Categories, Sport, add_sport, apply_category
from locations.hours import DAYS_FR, OpeningHours
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider


class UrbansoccerFRSpider(JSONBlobSpider):
    name = "urbansoccer_fr"
    item_attributes = {"brand": "UrbanSoccer", "brand_wikidata": "Q56318206"}
    name_is_branch = True
    start_urls = ["https://www.urbansoccer.fr/wp-json/wp/v2/centers-map"]

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Request]:
        item["branch"] = item["branch"].removeprefix("Centre de ")
        item["addr_full"] = feature["adresse"]
        item["website"] = feature["link"]
        item["phone"] = feature["telephone"] or None
        apply_category(Categories.LEISURE_SPORTS_CENTRE, item)
        add_sport(Sport.FIVE_A_SIDE, item)
        yield Request(feature["link"], callback=self.parse_hours, cb_kwargs={"item": item})

    def parse_hours(self, response: Response, item: Feature) -> Iterable[Feature]:
        oh = OpeningHours()
        for li in response.css("div.horaires li"):
            day = DAYS_FR[li.xpath("./p[1]/text()").get().strip()]
            start, end = li.xpath("./p[2]/text()").get().split(" - ")
            oh.add_range(day, start, end)
        item["opening_hours"] = oh
        yield item
