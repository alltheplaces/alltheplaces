import re
from typing import AsyncIterator

from scrapy import Item
from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.google_url import extract_google_position
from locations.hours import DAYS_DE, OpeningHours, sanitise_day
from locations.items import Feature
from locations.pipelines.address_clean_up import merge_address_lines
from locations.playwright_spider import PlaywrightSpider
from locations.settings import DEFAULT_PLAYWRIGHT_SETTINGS
from locations.user_agents import BROWSER_DEFAULT

DETAIL_URL = "https://www.coop.ch/de/unternehmen/standorte-und-oeffnungszeiten/detail.html/{}/{}.html"


class CoopCHSpider(SitemapSpider, PlaywrightSpider):
    name = "coop_ch"
    item_attributes = {"brand": "Coop", "brand_wikidata": "Q432564", "name": "Coop"}
    drop_attributes = {"twitter", "facebook"}
    sitemap_urls = ["https://www.coop.ch/sitemap.xml"]
    sitemap_rules = [("/de/standorte/", "parse")]
    custom_settings = {
        "USER_AGENT": BROWSER_DEFAULT,
        "ROBOTSTXT_OBEY": False,
        "DOWNLOAD_DELAY": 10,
    } | DEFAULT_PLAYWRIGHT_SETTINGS
    sitemap_follow = ["STORE-de-CHF-"]

    def parse(self, response: TextResponse) -> AsyncIterator[Item]:
        item = Feature()
        item["branch"] = (
            response.xpath('//*[@class="placeBasicInfo__title"]/text()').get().removeprefix("Coop Supermercato ")
        )
        item["street_address"] = merge_address_lines(
            response.xpath('//*[@class="placeBasicInfo__market"]//text()').getall()
        )
        item["postcode"] = response.xpath('//*[@class="placeBasicInfo__street"]/span/text()').get()
        item["city"] = response.xpath('//*[@class="placeBasicInfo__street"]/span[2]/text()').get()
        item["ref"] = item["website"] = response.url
        extract_google_position(item, response)
        apply_category(Categories.SHOP_SUPERMARKET, item)
        if lat_lon := re.search(r"\|(\d+\.\d+),(\d+\.\d+)", response.text):
            item["lat"] = lat_lon.group(1)
            item["lon"] = lat_lon.group(2)
        oh = OpeningHours()
        for day_time in response.xpath('//*[contains(@class,"placeOpeningHours__row ")]'):
            day = sanitise_day(
                day_time.xpath('.//*[@class="placeOpeningHours__day"]/text()').get().removesuffix("."), DAYS_DE
            )
            open_close_time = day_time.xpath('.//*[@class="placeOpeningHours__hours"]/text()').get()
            if open_close_time == "Geschlossen":
                oh.set_closed(day)
            else:
                open_time, close_time = open_close_time.split("-")
                oh.add_range(day=day, open_time=open_time.strip(), close_time=close_time.strip())
        item["opening_hours"] = oh
        yield item
