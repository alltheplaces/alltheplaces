import re
from urllib.parse import urlparse

from scrapy import Request

from locations.categories import Categories, apply_category
from locations.hours import DAYS_FR, OpeningHours, sanitise_day
from locations.structured_data_spider import StructuredDataSpider


class CmbFRSpider(StructuredDataSpider):
    name = "cmb_fr"
    item_attributes = {"brand": "Crédit Mutuel de Bretagne", "brand_wikidata": "Q3006236"}
    allowed_domains = ["www.cmb.fr"]
    start_urls = ["https://www.cmb.fr/reseau-bancaire-cooperatif/web/recherche-agence-credit-mutuel-de-bretagne"]
    name_is_branch = True
    search_for_facebook = False
    link_re = re.compile(r"web/recherche-agence-credit-mutuel-de-bretagne/[a-z0-9-]+(?:/[a-z0-9-]+){0,2}")

    def parse(self, response):
        yield from self.parse_links(response)

    def parse_links(self, response):
        parts = [p for p in urlparse(response.url).path.split("/") if p][3:]
        if len(parts) < 3:
            for href in set(self.link_re.findall(response.text)):
                yield Request(response.urljoin(href), callback=self.parse_links)
        else:
            yield from self.parse_sd(response)

    def post_process_item(self, item, response, ld_data, **kwargs):
        apply_category(Categories.BANK, item)
        item["ref"] = response.url
        oh = OpeningHours()
        for li in response.css(".open-hours li.day-item"):
            day = sanitise_day(li.css(".day-slots > span::text").get(), DAYS_FR)
            slots = li.css(".slots span::text").getall()
            ranges = [s for s in slots if s != "fermé" and not s.startswith("sur rdv :")]
            if not ranges:
                oh.set_closed(day)
            for slot in ranges:
                start, end = slot.split(" - ")
                oh.add_range(day, start.replace("h", ":").strip(), end.replace("h", ":").strip())
        item["opening_hours"] = oh
        yield item
