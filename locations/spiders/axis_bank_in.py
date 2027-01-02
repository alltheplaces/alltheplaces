import json
import re

from scrapy.http import Response
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.hours import DAYS_WEEKDAY, OpeningHours


class AxisBankINSpider(SitemapSpider):
    name = "axis_bank_in"
    item_attributes = {"brand": "Axis Bank", "brand_wikidata": "Q2003549"}
    custom_settings = {"CONCURRENT_REQUESTS": 1, "DOWNLOAD_TIMEOUT": 300}
    sitemap_urls = ["https://branch.axis.bank.in/sitemap.xml"]
    sitemap_rules = [(r"/location/[^/]+/[^/]+$", "parse")]
    drop_attributes = {"phone"}

    def parse(self, response: Response, **kwargs):
        data = "".join(
            json.loads(chunk) for chunk in re.findall(r'self\.__next_f\.push\(\[1,(".*?")\]\)', response.text, re.S)
        )
        decoder = json.JSONDecoder()
        for location in decoder.raw_decode(data, data.index('"branches":[') + len('"branches":'))[0]:
            item = DictParser.parse(location)
            item["ref"] = location["slug"]
            item["website"] = f'https://branch.axis.bank.in/{location["slug"]}/Home'
            item["addr_full"] = location["address"]
            item["postcode"] = location["pincode"]

            oh = OpeningHours()
            for days, key in [(DAYS_WEEKDAY, "weekdays"), (["Sa"], "saturday"), (["Su"], "sunday")]:
                # Unknown hours are "$undefined" or a lone dash.
                if " – " in (hours := location["hours"].get(key) or ""):
                    oh.add_days_range(days, *hours.split(" – "), time_format="%I:%M %p")
            item["opening_hours"] = oh

            name = item.pop("name")
            if location["type"] == "atm":
                apply_category(Categories.ATM, item)
            else:
                item["branch"] = name.removeprefix("Axis Bank - ")
                apply_category(Categories.BANK, item)
            yield item

        if "page=" not in response.url:
            for page in range(2, decoder.raw_decode(data, data.index('"total_pages":') + 14)[0] + 1):
                yield response.follow(f"{response.url}?page={page}")
