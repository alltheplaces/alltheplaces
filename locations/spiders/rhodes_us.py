import re

import scrapy

from locations.categories import Categories, apply_category
from locations.google_url import extract_google_position
from locations.hours import DAYS, OpeningHours
from locations.items import Feature
from locations.user_agents import BROWSER_DEFAULT


class RhodesUSSpider(scrapy.Spider):
    name = "rhodes_us"
    item_attributes = {"brand": "Rhodes", "brand_wikidata": "Q114570150"}
    start_urls = ["https://rhodes101.com/locations/"]
    requires_proxy = True
    custom_settings = {"USER_AGENT": BROWSER_DEFAULT}

    def parse(self, response, **kwargs):
        for store in response.css(".e-loop-item"):
            item = Feature()
            item["ref"] = re.search(r"post-(\d+)", store.attrib["class"]).group(1)
            headings = store.css("h3 a::text").getall()
            item["street_address"] = headings[0]
            item["city"] = headings[1].removesuffix(",")
            item["state"] = headings[2]
            item["postcode"] = headings[3]
            if phone := store.css('a[href^="tel:"]::attr(href)').get():
                item["phone"] = phone.removeprefix("tel:")
            item["website"] = store.css("h2 a::attr(href)").get()
            title = store.css("h2 a::text").get()
            if " – " in title:
                item["branch"] = title.split(" – ", 1)[1]
            if "location_categories-twenty-four" in store.attrib["class"]:
                oh = OpeningHours()
                oh.add_days_range(DAYS, "00:00", "23:59")
                item["opening_hours"] = oh
            extract_google_position(item, store)
            apply_category(Categories.SHOP_CONVENIENCE, item)
            yield item
