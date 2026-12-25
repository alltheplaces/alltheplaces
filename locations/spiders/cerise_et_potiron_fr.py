import re
from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import DAYS, OpeningHours
from locations.items import Feature
from locations.storefinders.wordpress_heron_foods_spider import WordpressHeronFoodsSpider


class CeriseEtPotironFRSpider(WordpressHeronFoodsSpider):
    name = "cerise_et_potiron_fr"
    item_attributes = {"brand": "Cerise et Potiron", "brand_wikidata": "Q91634572"}
    domain = "www.cerise-et-potiron.fr"
    radius = 600
    lat = 45.7490921
    lon = 4.8419781

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        apply_category(Categories.SHOP_GREENGROCER, item)
        yield item

    def pares_opening_hours(self, feature: dict) -> OpeningHours:
        oh = OpeningHours()
        for index, day in enumerate(DAYS):
            # Two fields per day: opening and closing time, or a whole range each, e.g. "08h00 - 12:30" and "14:30 à 19:30".
            hours = "{} {}".format(feature["op"][str(index * 2)], feature["op"][str(index * 2 + 1)])
            times = [f"{hour}:{minute}" for hour, minute in re.findall(r"(\d{1,2})[:h](\d{2})", hours.lower())]
            if "fermé" in hours.lower():
                oh.set_closed(day)
            for open_time, close_time in zip(times[::2], times[1::2]):
                oh.add_range(day, open_time, close_time)
        return oh
