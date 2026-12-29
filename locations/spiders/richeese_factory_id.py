import re

from scrapy import Spider

from locations.categories import Categories, apply_category
from locations.hours import DAYS, OpeningHours
from locations.items import Feature


class RicheeseFactoryIDSpider(Spider):
    name = "richeese_factory_id"
    item_attributes = {"brand": "Richeese Factory", "brand_wikidata": "Q22915087"}
    start_urls = ["https://richeesefactory.com/outlets/"]

    def parse(self, response, **kwargs):
        js = response.xpath('//script[contains(text(), "L.marker")]').get()
        for store in re.finditer(
            r"storeId = (\d+);.*?L\.marker\(\[(-?[\d.]+), (-?[\d.]+)\].*?desc = `<b>(.*?)</b>\s*<br>\s*(.*?)\s*<br>\s*(\+\d+)(.*?)`;",
            js,
            re.S,
        ):
            item = Feature()
            item["ref"] = store.group(1)
            item["lat"] = store.group(2)
            item["lon"] = store.group(3)
            item["branch"] = store.group(4).partition("Factory ")[2]
            if item["branch"] == "RFREF":  # Dummy test record published in the locator data
                continue
            item["street_address"] = store.group(5)
            item["phone"] = store.group(6)
            if "Buka 24 jam" in store.group(7):
                item["opening_hours"] = "24/7"
            elif hours := re.search(r"(\d\d:\d\d)\s*-\s*(\d\d:\d\d)", store.group(7)):
                oh = OpeningHours()
                oh.add_days_range(DAYS, hours.group(1), hours.group(2))
                item["opening_hours"] = oh
            apply_category(Categories.FAST_FOOD, item)
            yield item
