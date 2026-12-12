import re
from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.hours import DAYS_FR, OpeningHours, sanitise_day
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class VivasonFRSpider(SitemapSpider, StructuredDataSpider):
    name = "vivason_fr"
    item_attributes = {"brand": "VivaSon", "brand_wikidata": "Q109832807"}
    sitemap_urls = ["https://www.vivason.fr/sitemap.xml"]
    sitemap_rules = [(r"/centre-audition/", "parse_sd")]
    wanted_types = ["Store"]
    name_is_branch = True
    SESSION = re.compile(r"(\d{1,2})h(\d{2})?\s*à\s*(\d{1,2})h(\d{2})?")

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item["branch"] = re.sub(r"^Audioprothésiste | - VivaSon$", "", item["branch"], flags=re.I)
        oh = OpeningHours()
        for row in response.xpath('//div[@class="day"]'):
            day = sanitise_day(row.xpath("./strong/text()").get(), DAYS_FR)
            times = row.xpath("./span/text()").get()
            if not day or not times:
                continue
            if "fermé" in times.lower():
                oh.set_closed(day)
                continue
            for open_h, open_m, close_h, close_m in self.SESSION.findall(times):
                oh.add_range(day, f"{open_h}:{open_m or '00'}", f"{close_h}:{close_m or '00'}")
        item["opening_hours"] = oh
        apply_category(Categories.SHOP_HEARING_AIDS, item)
        yield item
