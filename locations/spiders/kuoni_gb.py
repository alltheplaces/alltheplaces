from collections.abc import Iterator

import chompjs
from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.hours import OpeningHours, sanitise_day
from locations.items import Feature
from locations.react_server_components import parse_rsc


class KuoniGBSpider(SitemapSpider):
    name = "kuoni_gb"
    item_attributes = {"brand": "Kuoni", "brand_wikidata": "Q684355"}
    sitemap_urls = ["https://www.kuoni.co.uk/sitemap.xml"]
    sitemap_rules = [(r"/stores/(?!find-a-store/)[^/]+/$", "parse")]

    def parse(self, response: TextResponse) -> Iterator[Feature]:
        address = response.xpath(
            '(//h2[contains(concat(" ", normalize-space(@class), " "), " MuiTypography-display5 ")])[1]'
        )
        scripts = response.xpath("//script[starts-with(text(), 'self.__next_f.push([1,')]/text()").getall()
        flight = "".join(chompjs.parse_js_object(script)[1] for script in scripts)
        location = DictParser.get_nested_key(dict(parse_rsc(flight.encode())), "location")

        item = Feature()
        item["ref"] = response.url
        item["branch"] = response.xpath("//h1/text()").get()
        item["addr_full"] = address.xpath("normalize-space()").get()
        item["phone"] = response.xpath('//a[img[@src="/icons/store-detail-phone.svg"]]/@href').get()
        item["website"] = response.url
        item["lat"] = location["lat"]
        item["lon"] = location["lng"]

        hours = OpeningHours()
        for row in address.xpath("following-sibling::div[1]/div"):
            day = sanitise_day(row.xpath("./p[1]/text()").get())
            value = row.xpath("./p[2]/text()").get()
            if value.lower() == "closed":
                hours.set_closed(day)
            else:
                opening, closing = value.split(" - ")
                hours.add_range(day, opening, closing, time_format="%I:%M%p")
        item["opening_hours"] = hours

        apply_category(Categories.SHOP_TRAVEL_AGENCY, item)
        yield item
