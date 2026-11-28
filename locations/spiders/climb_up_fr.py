import re
from typing import Iterable
from urllib.parse import urlparse

from scrapy.http import TextResponse

from locations.categories import Categories, Sport, add_sport, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class ClimbUpFRSpider(StructuredDataSpider):
    name = "climb_up_fr"
    item_attributes = {"brand": "Climb Up", "brand_wikidata": "Q135490019", "name": "Climb Up"}
    start_urls = ["https://www.climb-up.fr/les-salles/"]
    wanted_types = ["SportsActivityLocation"]
    name_is_branch = True
    search_for_facebook = False

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        if "climb-up.fr" not in item["website"]:
            return
        item["ref"] = urlparse(item["website"]).hostname
        street_address, postcode, city = re.match(r"^(.*),\s*(\d{5})\s+(.+?)\s*$", item["addr_full"]).groups()
        item["street_address"] = street_address
        item["postcode"] = postcode
        item["city"] = city
        item.pop("addr_full")
        apply_category(Categories.LEISURE_SPORTS_CENTRE, item)
        add_sport(Sport.CLIMBING, item)
        yield item
