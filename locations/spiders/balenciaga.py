import scrapy

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.hours import OpeningHours
from locations.playwright_spider import PlaywrightSpider
from locations.settings import DEFAULT_PLAYWRIGHT_SETTINGS
from locations.user_agents import BROWSER_DEFAULT


class BalenciagaSpider(PlaywrightSpider):
    name = "balenciaga"
    item_attributes = {"brand": "Balenciaga", "brand_wikidata": "Q1530892"}
    allowed_domains = ["balenciaga.com"]
    start_urls = ["https://www.balenciaga.com/en-us/storelocator"]
    custom_settings = DEFAULT_PLAYWRIGHT_SETTINGS | {
        "ROBOTSTXT_OBEY": False,
        "USER_AGENT": BROWSER_DEFAULT,
        "PLAYWRIGHT_DEFAULT_NAVIGATION_TIMEOUT": 180 * 1000,
    }

    def parse(self, response):
        countries = response.xpath('//select[@id="country"]/option/@value').getall()
        for country in countries:
            url = f"https://www.balenciaga.com/on/demandware.store/Sites-BAL-R-NOAM-Site/en_US/Stores-FindStoresData?countryCode={country}"
            yield scrapy.Request(url=url, callback=self.store_parse)

    def store_parse(self, response):
        for store in response.json()["storesData"]["stores"]:
            item = DictParser.parse(store)
            item["website"] = store.get("detailsUrl")
            item["branch"] = item.pop("name")
            oh = OpeningHours()
            for day, hour in store.get("openingHours").items():
                if hour.get("openFromTo") == "NO DATA":
                    continue
                oh.add_range(day, hour.get("open"), hour.get("close"), time_format="%H:%M:%S")
            item["opening_hours"] = oh

            apply_category(Categories.SHOP_CLOTHES, item)
            yield item
