import json

import scrapy

from locations.dict_parser import DictParser
from locations.user_agents import BROWSER_DEFAULT


class HermesSpider(scrapy.Spider):
    name = "hermes"
    item_attributes = {
        "brand": "Hermès",
        "brand_wikidata": "Q843887",
    }
    allowed_domains = ["hermes.com"]
    start_urls = ["https://www.hermes.com/uk/en/sitemaps/stores.xml"]
    custom_settings = {"ROBOTSTXT_OBEY": False, "USER_AGENT": BROWSER_DEFAULT}

    def parse(self, response):
        # Each store page has a version for every country site, with the store's country name translated in the path
        websites = {}
        response.selector.remove_namespaces()
        for url in response.xpath("//url"):
            shop_id = url.xpath("./loc/text()").get().rstrip("/").rsplit("-", 1)[1]
            for link in url.xpath("./link"):
                country = link.xpath("@hreflang").get().rsplit("-", 1)[1]
                websites.setdefault(shop_id, {}).setdefault(country, link.xpath("@href").get())
        yield scrapy.Request(
            "https://www.hermes.com/us/en/find-store/", callback=self.parse_stores, cb_kwargs={"websites": websites}
        )

    def parse_stores(self, response, websites):
        raw_data = DictParser.get_nested_key(
            json.loads(response.xpath('//*[@id="hermes-state"]/text()').get()), "shops"
        )
        for store in raw_data:
            if store.get("geoCoordinates"):
                store.update(store.pop("geoCoordinates"))
            item = DictParser.parse(store)
            item["branch"] = store["shortTitle"].replace("Hermès ", "")
            item["street_address"] = store["streetAddress1"]
            item["ref"] = store.get("shopId")
            item["website"] = websites.get(item["ref"], {}).get(
                store["countryCode"], f'https://www.hermes.com/uk/en/{store["url"]}'
            )
            yield item
