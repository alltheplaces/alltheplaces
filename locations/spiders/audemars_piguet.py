import json
from typing import Any, Iterable

from scrapy.http import Response
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.items import Feature
from locations.storefinders.yext_answers import YextAnswersSpider


class AudemarsPiguetSpider(SitemapSpider):
    name = "audemars_piguet"
    item_attributes = {"brand": "Audemars Piguet", "brand_wikidata": "Q667425", "name": "Audemars Piguet"}
    sitemap_urls = ["https://www.audemarspiguet.com/en/sitemap.xml"]
    sitemap_rules = [(r"/en/stores/[^/]+$", "parse")]

    def parse(self, response: Response, **kwargs: Any) -> Iterable[Feature]:
        store = json.loads(response.xpath('//attribute::*[name()=":store"]').get())
        if not store["c_visible"] or store["c_titleBoutiqueType"] not in ("AP_BOUTIQUE", "AP_HOUSE"):
            return
        item = DictParser.parse(store)
        item["ref"] = store["meta"]["id"]
        item["branch"] = item.pop("name").removeprefix("Audemars Piguet ").removeprefix("Boutique ")
        item["website"] = response.url
        item["email"] = store["emails"][0]
        item["opening_hours"] = YextAnswersSpider.parse_opening_hours(store["hours"])
        image = store["photoGallery"][0]["image"]["url"]
        if "XbNhCNYe8y__TqUL2sxJCsKdCReuOZdONWTrIcbMUgs" not in image:  # Placeholder shared by a dozen boutiques
            item["image"] = image
        apply_category(Categories.SHOP_WATCHES, item)
        yield item
