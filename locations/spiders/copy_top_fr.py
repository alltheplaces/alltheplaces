import re

from scrapy import Request

from locations.hours import DAYS_FR, OpeningHours
from locations.structured_data_spider import StructuredDataSpider


class CopyTopFRSpider(StructuredDataSpider):
    name = "copy_top_fr"
    item_attributes = {"brand": "Copy-Top", "brand_wikidata": "Q101281603"}
    start_urls = ["https://www.copytop.com/imprimerie-copytop"]
    wanted_types = ["HomeGoodsStore"]
    name_is_branch = True
    drop_attributes = {"facebook", "twitter"}

    def parse(self, response):
        for path in re.findall(r"url:'(/imprimerie-copytop/[^']+)'", response.text):
            # Remote sales office without a shop, its coordinates are also broken
            if "agence-commerciale-a-distance" not in path:
                yield Request(response.urljoin(path), callback=self.parse_sd)

    def post_process_item(self, item, response, ld_data):
        # The structured data gives the same hours for every shop, the page lists each shop's own
        oh = OpeningHours()
        for line in response.css(".schedule-agency li ::text").getall():
            day, times = line.split(" : ")
            ranges = re.findall(r"(\d\dh\d\d) - (\d\dh\d\d)", times)
            if not ranges:
                oh.set_closed(DAYS_FR[day])
            for open_time, close_time in ranges:
                oh.add_range(DAYS_FR[day], open_time, close_time, "%Hh%M")
        item["opening_hours"] = oh
        yield item
