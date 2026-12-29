import re
from typing import Iterable

from scrapy import Spider
from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.items import Feature

STORE_RE = re.compile(
    r'\{"id":(?P<id>\d+),"adres":"(?P<adres>[^"]+)","link":"(?P<link>[^"]+)",'
    r'"title":"[^"]+","lat":(?P<lat>[\d.]+),"lng":(?P<lng>[\d.]+)\}'
)
ADDRESS_RE = re.compile(r"^(?P<street>.+?), (?P<postcode>\d{4} ?[A-Z]{2}),? (?P<city>.+)$")


class FeboNLSpider(Spider):
    name = "febo_nl"
    item_attributes = {"brand": "FEBO", "brand_wikidata": "Q582245"}
    start_urls = ["https://www.febo.nl/locaties/"]

    def parse(self, response: TextResponse) -> Iterable[Feature]:
        for store in STORE_RE.finditer(response.text):
            item = Feature()
            item["ref"] = store.group("id")
            item["lat"] = float(store.group("lat"))
            item["lon"] = float(store.group("lng"))
            item["website"] = store.group("link")
            if match := ADDRESS_RE.match(store.group("adres")):
                item["street_address"] = match.group("street")
                item["postcode"] = match.group("postcode")
                item["city"] = match.group("city")
            apply_category(Categories.FAST_FOOD, item)
            yield item
