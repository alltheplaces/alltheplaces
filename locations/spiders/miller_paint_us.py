import json
import re
from typing import Any, Iterable

from scrapy import Request, Spider
from scrapy.http import Response

from locations.hours import OpeningHours
from locations.items import Feature


class MillerPaintUSSpider(Spider):
    name = "miller_paint_us"
    item_attributes = {"brand": "Miller Paint", "brand_wikidata": "Q110543288"}
    start_urls = ["https://www.millerpaint.com/stores/"]

    def parse(self, response: Response, **kwargs: Any) -> Iterable[Request]:
        pins = json.loads(re.search(r"\n\s*pins: (\[.+\]),?\n", response.text).group(1))
        for pin in pins:
            # The map also shows independent dealers that stock Miller Paint.
            if not pin["title"].startswith("Miller Paint"):
                continue
            item = Feature()
            item["ref"] = pin["id"]
            item["branch"] = re.split(r" [-–] ", pin["title"], maxsplit=1)[1]
            item["lat"], item["lon"] = pin["latlng"]
            item["website"] = re.search(r'href="([^"]+)"', pin["tooltipContent"]).group(1)
            yield Request(item["website"], callback=self.parse_store, cb_kwargs={"item": item})

    def parse_store(self, response: Response, item: Feature) -> Iterable[Feature]:
        item["image"] = response.xpath('//meta[@property="og:image"]/@content').get()
        # Stores that moved into a combined Rodda-Miller store keep a stub page with a "Relocated" image;
        # the combined store is in rodda_paint_us.
        if "/Relocated-" in item["image"]:
            return
        details = response.xpath('//div[@class="fl-rich-text"][h2]')
        item["addr_full"] = details.xpath("./h4/text()").get()
        item["phone"] = details.xpath("./h4/a/text()").get()
        item["opening_hours"] = OpeningHours()
        item["opening_hours"].add_ranges_from_string(
            " ".join(details.xpath("./h5/following-sibling::p[1]//text()").getall())
        )
        yield item
