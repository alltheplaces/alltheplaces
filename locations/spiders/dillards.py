import chompjs
from scrapy.linkextractors import LinkExtractor
from scrapy.spiders import CrawlSpider, Rule

from locations.dict_parser import DictParser
from locations.hours import OpeningHours
from locations.user_agents import BROWSER_DEFAULT


class DillardsSpider(CrawlSpider):
    name = "dillards"
    item_attributes = {"brand": "Dillard's", "brand_wikidata": "Q844805"}
    start_urls = ["https://www.dillards.com/stores/all"]
    rules = [Rule(LinkExtractor(allow=r"/stores/[^/]+/[^/]+/\d+$"), callback="parse_store")]
    custom_settings = {"USER_AGENT": BROWSER_DEFAULT}

    def parse_store(self, response):
        script = response.xpath('//script/text()[contains(., "__INITIAL_STATE__")]').get()
        store = chompjs.parse_js_object(script)["contentData"]["store"]
        item = DictParser.parse(store)
        item["ref"] = store["identifier"]
        item["branch"] = item.pop("name")
        item["street_address"] = store["address1"]
        item["website"] = response.url

        item["opening_hours"] = OpeningHours()
        for rule in store["attr_hours"]:
            day, times = rule.split("|")
            item["opening_hours"].add_range(day.split(" ")[0], *times.split(" - "), "%I:%M %p")

        yield item
