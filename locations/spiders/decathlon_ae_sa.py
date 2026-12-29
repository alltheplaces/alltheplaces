import re

import chompjs
from scrapy import Selector, Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.hours import OpeningHours
from locations.spiders.decathlon_fr import DecathlonFRSpider


class DecathlonAESASpider(Spider):
    name = "decathlon_ae_sa"
    item_attributes = DecathlonFRSpider.item_attributes
    start_urls = ["https://decathlon.ae/pages/stores", "https://decathlon.com.sa/pages/stores"]

    def parse(self, response: Response, **kwargs):
        for store in chompjs.parse_js_object(
            response.text[re.search(r"var storeLocalisation\s*=\s*", response.text).end() :]
        ):
            item = DictParser.parse(store)
            item["branch"] = item.pop("name").removeprefix("Decathlon ").split(" (")[0]
            hours = " ".join(Selector(text=store["openingHours"]).xpath("//text()").getall())
            # Some stores only give a closing time for Friday; leave hours unset rather than mark Friday closed.
            if "Closes at" not in hours:
                item["opening_hours"] = OpeningHours()
                item["opening_hours"].add_ranges_from_string(hours)
            apply_category(Categories.SHOP_SPORTS, item)
            yield item
