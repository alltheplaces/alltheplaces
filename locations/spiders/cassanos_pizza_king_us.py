import re
from typing import Iterable

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.items import Feature


class CassanosPizzaKingUSSpider(Spider):
    name = "cassanos_pizza_king_us"
    item_attributes = {"brand": "Cassano's Pizza King", "brand_wikidata": "Q5049258"}
    start_urls = ["https://cassanos.arrowpos.com/locator"]

    def parse(self, response: Response) -> Iterable[Feature]:
        stores = {}
        for li in re.findall(r'store-locator-item">(.*?)</li>', response.text, re.S):
            number, name, url = re.search(
                r"Cassano&#039;s (?:#(\d+) - |- )?(.+?)<br />.*?href=\"(https://cassanos\.arrowpos\.com/cassanos_[a-z0-9_]+)\"",
                li,
                re.S,
            ).groups()
            stores[url] = (number, name)
        for location in re.finditer(
            r'ol\.Feature\(\{store_info: \{phone: "[^"]*",hours: "[^"]*",address: "([^"]*)",address_csz: "([^"]*)",distance: [^,]*,order_now_url: "([^"]*)"\},geometry: new ol\.geom\.Point\(ol\.proj\.fromLonLat\(\[\s*(-?[\d.]+),(-?[\d.]+)\]\)\)\}\)',
            response.text,
        ):
            street, csz, url, lon, lat = location.groups()
            number, name = stores[url]
            item = Feature()
            item["ref"] = number or url.removeprefix("https://cassanos.arrowpos.com/cassanos_")
            item["branch"] = name
            item["street_address"] = street.strip()
            item["city"], item["state"], item["postcode"] = re.match(r"(.+), ([A-Z]{2}) (\d{5})", csz).groups()
            item["lat"] = lat
            item["lon"] = lon
            item["website"] = url
            apply_category(Categories.RESTAURANT, item)
            yield item
