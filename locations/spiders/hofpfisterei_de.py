from typing import Any

from scrapy import Selector
from scrapy.http import Response
from scrapy.spiders import XMLFeedSpider

from locations.categories import Categories, apply_category
from locations.hours import DAYS_DE, OpeningHours
from locations.items import Feature


class HofpfistereiDESpider(XMLFeedSpider):
    name = "hofpfisterei_de"
    item_attributes = {"brand": "Hofpfisterei", "brand_wikidata": "Q1623217"}
    allowed_domains = ["www.hofpfisterei.de"]
    start_urls = [
        "https://www.hofpfisterei.de/vs_genxml.php?lat=48.137154&lng=11.576124&radius=1000&scope=filialen&autoradius=0"
    ]
    itertag = "marker"

    def parse_node(self, response: Response, selector: Selector) -> Any:
        item = Feature()
        item["ref"] = selector.xpath("@fid").get()
        item["lat"] = selector.xpath("@lat").get()
        item["lon"] = selector.xpath("@lng").get()
        item["phone"] = selector.xpath("@tel").get()

        street, _, city_line = selector.xpath("@address").get().partition("<br />")
        item["street_address"] = street
        item["postcode"], _, item["city"] = city_line.partition(" ")

        branch = selector.xpath("@name").get().partition("<br />")[2]
        if branch != item["city"]:
            item["branch"] = branch

        oh = OpeningHours()
        oh.add_ranges_from_string(
            "{} {}".format(selector.xpath("@open1").get(), selector.xpath("@open2").get()), days=DAYS_DE
        )
        item["opening_hours"] = oh

        apply_category(Categories.SHOP_BAKERY, item)

        return item
