import re

from chompjs import parse_js_object
from scrapy.linkextractors import LinkExtractor
from scrapy.spiders import CrawlSpider, Rule

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours, sanitise_day
from locations.structured_data_spider import StructuredDataSpider


class DistriclubmedicalFRSpider(CrawlSpider, StructuredDataSpider):
    name = "districlubmedical_fr"
    item_attributes = {"brand": "Distri Club Medical", "name": "Distri Club Medical"}
    start_urls = ["https://districlubmedical.fr/magasins"]
    rules = [
        Rule(LinkExtractor(allow=r"/magasins/[A-Z]+$"), callback="parse_sd", follow=True),
    ]
    name_is_branch = True

    def iter_linked_data(self, response):
        for ld_text in response.xpath('//script[@type="application/ld+json"]//text()').getall():
            # The image URL is emitted unquoted, breaking strict JSON parsers
            ld_text = re.sub(r'(?<!["\w])(https?://[^\s"\],}]+)', r'"\1"', ld_text)
            try:
                ld_obj = parse_js_object(ld_text)
            except ValueError:
                continue
            if isinstance(ld_obj, dict):
                yield ld_obj

    def post_process_item(self, item, response, ld_data):
        apply_category(Categories.SHOP_MEDICAL_SUPPLY, item)
        fb = (item.get("facebook") or "").replace("https://", "").replace("http://", "").replace("www.", "").rstrip("/")
        if fb == "facebook.com/districlubmedical":
            # National brand page shared by several stores, not branch-specific
            item["facebook"] = None
        branch = item.get("branch") or ""
        if branch.upper().startswith("DISTRI CLUB MEDICAL "):
            item["branch"] = branch[len("DISTRI CLUB MEDICAL ") :]
        if not item.get("street_address"):
            lines = [t.strip() for t in response.css(".c-store__address ::text").getall() if t.strip()]
            if lines:
                item["street_address"] = lines[0]
        specs = ld_data.get("openingHoursSpecification") or []
        if isinstance(specs, dict):
            specs = [specs]
        oh = OpeningHours()
        for rule in specs:
            days = rule.get("dayOfWeek") or []
            if isinstance(days, str):
                days = [days]
            days = [d for d in (sanitise_day(day) or OpeningHours.map_day_to_english(day) for day in days) if d]
            if not days:
                continue
            opens, closes = rule.get("opens"), rule.get("closes")
            # A missing or zero-length range (e.g. 23:52-23:52) encodes a closed day
            if not opens or not closes or opens == closes:
                oh.set_closed(days)
            else:
                oh.add_days_range(days, opens, closes)
        item["opening_hours"] = oh
        yield item
