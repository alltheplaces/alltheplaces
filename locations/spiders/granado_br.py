import re

import scrapy

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.hours import DAYS_PT, OpeningHours, sanitise_day

STORE_RE = re.compile(
    r'\{code:"(?P<ref>\d+)",name:"(?P<name>(?:[^"\\]|\\.)*)",street:"(?P<street>(?:[^"\\]|\\.)*)",'
    r'city:"(?P<city>(?:[^"\\]|\\.)*)",region:"(?P<region>(?:[^"\\]|\\.)*)",postcode:"(?P<postcode>[^"]*)",'
    r"phones:(?:\$R\[\d+\]=)?\[(?P<phones>[^\]]*)\],whatsapp:(?:\"[^\"]*\"|null),"
    r"latitude:(?P<lat>-?[\d.]+),longitude:(?P<lon>-?[\d.]+),distanceKm:null,"
    r'todayHours:(?:"[^"]*"|null),showSchedule:![01],hours:(?:\$R\[\d+\]=)?\[(?P<hours>.*?)\],urlKey:"[^"]+"\}'
)
HOURS_RE = re.compile(
    r'day:"(?P<day>[^"]+)",open:"(?P<open>[\d:]*)",close:"(?P<close>[\d:]*)",isOpen:!(?P<is_open>[01])'
)


class GranadoBRSpider(scrapy.Spider):
    name = "granado_br"
    item_attributes = {"brand": "Granado", "brand_wikidata": "Q9698089"}
    start_urls = ["https://www.granado.com.br/granado/lojas"]

    def parse(self, response, **kwargs):
        for match in STORE_RE.finditer(response.text):
            store = match.groupdict()
            phones = re.findall(r'"([^"]+)"', store.pop("phones"))
            if phones:
                store["phone"] = phones[0]
            item = DictParser.parse(store)
            item["branch"] = item.pop("name")
            hours = list(HOURS_RE.finditer(store["hours"]))
            if any(h.group("is_open") == "0" for h in hours):
                oh = OpeningHours()
                for h in hours:
                    if h.group("is_open") == "1":
                        oh.set_closed(sanitise_day(h.group("day"), DAYS_PT))
                    else:
                        oh.add_range(sanitise_day(h.group("day"), DAYS_PT), h.group("open"), h.group("close"))
                item["opening_hours"] = oh
            apply_category(Categories.SHOP_PERFUMERY, item)
            yield item
