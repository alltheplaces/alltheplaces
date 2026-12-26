from typing import Iterable
from urllib.parse import urljoin

from scrapy import Selector

from locations.categories import Categories, apply_category
from locations.hours import CLOSED_DE, DAYS_DE, OpeningHours
from locations.items import Feature
from locations.storefinders.wp_go_maps import WpGoMapsSpider


class BaeckermeisterHaferkampDESpider(WpGoMapsSpider):
    name = "baeckermeister_haferkamp_de"
    item_attributes = {"brand": "Bäckermeister Haferkamp", "brand_wikidata": "Q142888191"}
    allowed_domains = ["baeckermeister-haferkamp.de"]
    map_id = 1

    def post_process_item(self, item: Feature, location: dict) -> Iterable[Feature]:
        item.pop("name", None)
        item["website"] = urljoin("https://baeckermeister-haferkamp.de", location["link"])
        if description := location.get("description"):
            selector = Selector(text=description)
            if phone := selector.css('a[href^="tel:"]::attr(href)').get():
                item["phone"] = phone.removeprefix("tel:")
            oh = OpeningHours()
            for line in selector.css("p::text").getall():
                oh.add_ranges_from_string(line, days=DAYS_DE, closed=CLOSED_DE)
            if oh.as_opening_hours():
                item["opening_hours"] = oh
        apply_category(Categories.SHOP_BAKERY, item)
        yield item
