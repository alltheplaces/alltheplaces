import json
from typing import Any, Iterable

from scrapy.http import Response
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.hours import DAYS_FULL, OpeningHours
from locations.items import Feature


class AudemarsPiguetSpider(SitemapSpider):
    name = "audemars_piguet"
    item_attributes = {"brand": "Audemars Piguet", "brand_wikidata": "Q667425"}
    sitemap_urls = ["https://www.audemarspiguet.com/en/sitemap.xml"]
    sitemap_rules = [(r"/en/stores/[^/]+$", "parse")]

    def parse(self, response: Response, **kwargs: Any) -> Iterable[Feature]:
        store = json.loads(response.xpath('//attribute::*[name()=":store"]').get())
        if not store["c_visible"] or store["c_titleBoutiqueType"] not in ("AP_BOUTIQUE", "AP_HOUSE"):
            return
        item = DictParser.parse(store)
        item["ref"] = store["meta"]["id"]
        item["website"] = response.url
        if emails := store.get("emails"):
            item["email"] = emails[0]
        if gallery := store.get("photoGallery"):
            if "XbNhCNYe8y__TqUL2sxJCsKdCReuOZdONWTrIcbMUgs" not in (image := gallery[0]["image"]["url"]):
                item["image"] = image
        oh = OpeningHours()
        for day in DAYS_FULL:
            spec = store["hours"][day.lower()]
            if spec["isClosed"]:
                oh.set_closed(day)
            for interval in spec["openIntervals"]:
                oh.add_range(day, interval["start"], interval["end"])
        item["opening_hours"] = oh
        apply_category(Categories.SHOP_WATCHES, item)
        yield item
