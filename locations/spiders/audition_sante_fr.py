import json
import re

from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.hours import OpeningHours
from locations.pipelines.address_clean_up import merge_address_lines


class AuditionSanteFRSpider(SitemapSpider):
    name = "audition_sante_fr"
    item_attributes = {"brand": "Audition Santé", "brand_wikidata": "Q141156321"}
    sitemap_urls = ["https://www.auditionsante.fr/sitemap.xml"]
    sitemap_rules = [(r"/centre-auditif/[^/]+/[^/]+/[^/]+_s_\w+/$", "parse")]

    def parse(self, response):
        store = json.loads(
            re.search(
                r"storeData\":({.+?}),\"timeFormat\":",
                response.xpath('//*[contains(text(),"storeData")]/text()').get().replace("\\", ""),
            ).group(1)
        )
        if not store:
            return
        item = DictParser.parse(store)
        item["street_address"] = merge_address_lines([store["addressLine1"], store["addressLine2"]])
        item["branch"] = (
            item.pop("name")
            .removeprefix("Audioprothésiste ")
            .removesuffix(" Audition Santé")
            .removesuffix(" AuditionSanté")
        )
        item["website"] = response.url

        item["opening_hours"] = OpeningHours()
        for day in store["hours"]:
            if day["isClosed"]:
                item["opening_hours"].set_closed(day["day"])
            for interval in day["openIntervals"] or []:
                item["opening_hours"].add_range(day["day"], interval["start"], interval["end"])
        if m := re.search(r'\\"latitude\\":(-?\d+\.\d+),\\"longitude\\":(-?\d+\.\d+)', response.text):
            item["lat"], item["lon"] = m.groups()

        apply_category(Categories.SHOP_HEARING_AIDS, item)
        yield item
