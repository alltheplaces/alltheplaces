import json
from typing import Any, Iterable

from scrapy.http import Response
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.hours import OpeningHours, sanitise_day
from locations.items import Feature


class ChoptUSSpider(SitemapSpider):
    name = "chopt_us"
    item_attributes = {"brand": "Chopt", "brand_wikidata": "Q17509305"}
    sitemap_urls = ["https://www.choptsalad.com/robots.txt"]
    sitemap_rules = [(r"/location/[^/]+$", "parse")]

    def parse(self, response: Response, **kwargs: Any) -> Iterable[Feature]:
        location = json.loads(response.xpath('//script[@id="__NEXT_DATA__"]/text()').get())["props"]["pageProps"][
            "location"
        ]
        if location["is_closed"] or not location["is_published"]:
            return

        item = DictParser.parse(location)
        item["branch"] = item.pop("name")
        item["website"] = response.url

        item["opening_hours"] = OpeningHours()
        for hours in location["hours"]:
            if hours["service_type"] != "store":
                continue
            item["opening_hours"].add_range(
                sanitise_day(hours["day_name"]), hours["start_time"], hours["end_time"], time_format="%H:%M:%S"
            )

        apply_category(Categories.FAST_FOOD, item)
        item["extras"]["cuisine"] = "salad"

        yield item
