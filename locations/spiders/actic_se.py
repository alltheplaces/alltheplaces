import json
import re
from typing import Iterable

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.items import Feature


class ActicSESpider(Spider):
    name = "actic_se"
    item_attributes = {"brand": "Actic", "brand_wikidata": "Q10400539"}
    start_urls = ["https://www.actic.se/hitta-gym/"]

    def parse(self, response: Response) -> Iterable[Feature]:
        for match in re.findall(r"centers\.push\(({.*?})\);", response.text):
            centre = json.loads(match)
            item = Feature(
                ref=centre["centerId"],
                lat=centre["latitude"] or None,
                lon=centre["longitude"] or None,
                street_address=centre["address_address1"],
                city=centre["city"],
                postcode=centre["address_zip"],
                website=response.urljoin(centre["url"]),
            )
            if branch := centre["shortName"].removeprefix(centre["city"]).strip():
                item["branch"] = branch
            apply_category(Categories.GYM, item)
            yield item
