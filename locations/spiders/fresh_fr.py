import json
import re
from typing import Any, Iterable

from scrapy.http import Response
from scrapy.spiders import SitemapSpider

from locations.hours import OpeningHours
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class FreshFRSpider(SitemapSpider, StructuredDataSpider):
    name = "fresh_fr"
    item_attributes = {"brand": "Fresh", "brand_wikidata": "Q130214654"}
    sitemap_urls = ["https://www.fresh.fr/magasin-sitemap.xml"]
    sitemap_rules = [(r"/magasin/[^/]+/$", "parse_sd")]
    wanted_types = ["Store"]
    drop_attributes = {"facebook"}

    def post_process_item(self, item: Feature, response: Response, ld_data: dict, **kwargs: Any) -> Iterable[Feature]:
        item["branch"] = re.sub(r"^fresh ", "", item.pop("name"), flags=re.IGNORECASE)
        hours = json.loads(response.xpath("//@data-store-hours").get())
        item["opening_hours"] = OpeningHours()
        for day, times in hours["schedule"].items():
            if times:
                item["opening_hours"].add_range(day, times[0], times[1], "%H:%M:%S")
            else:
                item["opening_hours"].set_closed(day)
        yield item
