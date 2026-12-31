import json
import re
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
        branch = " ".join(item.pop("name").split()).removeprefix("Audemars Piguet ").removeprefix("Boutique ")
        branch = branch.removesuffix(" by Platinum Sands").removesuffix(" Boutique")
        item["branch"] = "AP " + branch if branch.startswith("House ") else branch
        if item["city"] == "Mexico":
            item["city"] = "Mexico City"
        street_address = item["street_address"].removeprefix("0, ")
        # Drop a leading number which is repeated later in the line, e.g. "535, 535 E Hyman Ave"
        street_address = re.sub(r"^(\d+), (?=.*\b\1[A-E]?\b)", "", street_address)
        # Cut off a trailing city, state and country
        item["street_address"] = re.split(rf", (?:{item['city']}|Miami Beach|Bal Harbour)(?=,|$)", street_address)[0]
        item["website"] = response.url
        item["email"] = store["emails"][0]
        item["opening_hours"] = YextAnswersSpider.parse_opening_hours(store["hours"])
        image = store["photoGallery"][0]["image"]["url"]
        if "XbNhCNYe8y__TqUL2sxJCsKdCReuOZdONWTrIcbMUgs" not in image:  # Placeholder shared by a dozen boutiques
            item["image"] = image
        apply_category(Categories.SHOP_WATCHES, item)
        yield item
