import json
import re

from scrapy.spiders import SitemapSpider

from locations.dict_parser import DictParser
from locations.hours import OpeningHours


class AuditionSanteFRSpider(SitemapSpider):
    name = "audition_sante_fr"
    item_attributes = {"brand": "Audition Santé", "brand_wikidata": "Q141156321"}
    sitemap_urls = ["https://www.auditionsante.fr/sitemap.xml"]
    sitemap_rules = [(r"/centre-auditif/[^/]+/[^/]+/[^/]+_s_\w+/$", "parse")]

    def parse(self, response):
        json_data = json.loads(
            re.search(
                r"storeData\":({.+?}),\"timeFormat\":",
                response.xpath('//*[contains(text(),"storeData")]/text()').get().replace("\\", ""),
            ).group(1)
        )
        if json_data:
            item = DictParser.parse(json_data)
            item["branch"] = item.pop("name")
            oh = OpeningHours()
            for day_time in json_data.get("hours"):
                day = day_time.get("day")
                if day_time.get("isClosed") is True:
                    oh.set_closed(day)
                else:
                    for interval in day_time.get("openIntervals"):
                        open_time = interval.get("start")
                        end_time = interval.get("end")
                        oh.add_range(day, open_time, end_time)
            item["opening_hours"] = oh
            if m := re.search(r'\\"latitude\\":(-?\d+\.\d+),\\"longitude\\":(-?\d+\.\d+)', response.text):
                item["lat"], item["lon"] = m.groups()

            yield item
