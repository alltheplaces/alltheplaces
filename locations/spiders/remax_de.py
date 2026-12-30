from typing import Iterable

from scrapy.http import TextResponse

from locations.hours import OpeningHours
from locations.items import Feature
from locations.playwright_spider import PlaywrightSpider
from locations.settings import DEFAULT_PLAYWRIGHT_SETTINGS
from locations.structured_data_spider import StructuredDataSpider
from locations.user_agents import BROWSER_DEFAULT


class RemaxDESpider(StructuredDataSpider, PlaywrightSpider):
    name = "remax_de"
    item_attributes = {"brand": "RE/MAX", "brand_wikidata": "Q965845"}
    start_urls = ["https://www.remax.de/en/real-estate-offices-agents"]
    custom_settings = {"ROBOTSTXT_OBEY": False, "USER_AGENT": BROWSER_DEFAULT} | DEFAULT_PLAYWRIGHT_SETTINGS
    requires_proxy = True

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        if ld_data.get("openingHoursSpecification"):
            oh = OpeningHours()
            for day_time in ld_data.get("openingHoursSpecification"):
                open_time = day_time.get("opens").replace(".", "")
                close_time = day_time.get("closes").replace(".", "")
                oh.add_days_range(day_time.get("dayOfWeek"), open_time, close_time, "%I:%M %p")
            item["opening_hours"] = oh
        yield item
