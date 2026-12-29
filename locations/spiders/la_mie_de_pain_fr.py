import re
from typing import Iterable

from scrapy import Request
from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import CLOSED_FR, DAYS_FR, DELIMITERS_FR, OpeningHours
from locations.items import Feature
from locations.storefinders.wp_go_maps import WpGoMapsSpider


class LaMieDePainFRSpider(WpGoMapsSpider):
    name = "la_mie_de_pain_fr"
    item_attributes = {"brand": "La Mie de Pain", "brand_wikidata": "Q136914714", "name": "La Mie de Pain"}
    allowed_domains = ["www.lamiedepain-boulangerie.fr"]
    map_id = 6

    def post_process_item(self, item: Feature, location: dict) -> Iterable[Feature]:
        item["branch"] = re.sub(r"^La Mie (de )?Pain\s*-?\s*", "", item.pop("name"))
        # Some pins have their coordinates in place of an address
        if re.fullmatch(r"[-\d.]+,\s*[-\d.]+", item["addr_full"]):
            item["addr_full"] = None
        apply_category(Categories.SHOP_BAKERY, item)
        if location["link"]:
            # A few shops have a second pin linking to the same page
            item["ref"] = item["website"] = location["link"]
            yield Request(item["website"], callback=self.parse_shop_page, cb_kwargs={"item": item})
        else:
            yield item

    def parse_shop_page(self, response: TextResponse, item: Feature) -> Iterable[Feature]:
        item["phone"] = response.xpath("//p").xpath("string()").re_first(r"T[ée]l\.?\s*:\s*([+\d][\d .]+\d)")
        hours = " ".join(response.xpath('//div[contains(@class, "mkdf-wh-item")]//text()').getall())
        item["opening_hours"] = OpeningHours()
        item["opening_hours"].add_ranges_from_string(
            re.sub(r"(\d{1,2})h(\d{2})?", lambda m: f"{m[1]}:{m[2] or '00'}", hours),
            days=DAYS_FR,
            delimiters=DELIMITERS_FR,
            closed=CLOSED_FR,
        )
        yield item
