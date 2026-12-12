import json

from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.hours import OpeningHours


class CarglassFRSpider(SitemapSpider):
    name = "carglass_fr"
    item_attributes = {"brand": "Carglass", "brand_wikidata": "Q1035997"}
    sitemap_urls = ["https://www.carglass.fr/centre/sitemap.xml"]
    drop_attributes = {"phone"}

    def parse(self, response):
        state = json.loads(response.xpath('//script[@id="ng-state"]/text()').get())
        branch = next(value for key, value in state.items() if key.startswith("branch-"))
        # drop locations that inside norauto car repair shops, the brand of these shops is norauto and already collected by norauto_fr spider
        if branch["addressLine1"].lower() == "norauto":
            return

        item = DictParser.parse(branch)
        item["ref"] = branch["foBranchId"]
        item["branch"] = item.pop("name")
        item["street_address"] = branch["addressLine1"]
        item["website"] = response.url
        item["opening_hours"] = OpeningHours()
        for day in branch["openingTime"]:
            if not day["timeRange"]:
                item["opening_hours"].set_closed(day["weekdayLabel"])
            for time_range in day["timeRange"]:
                item["opening_hours"].add_range(day["weekdayLabel"], time_range["start"], time_range["end"])
        apply_category(Categories.SHOP_CAR_REPAIR, item)
        yield item
