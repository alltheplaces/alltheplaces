from typing import Iterable

from scrapy import Selector
from scrapy.http import Response
from scrapy.spiders import XMLFeedSpider

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours
from locations.items import Feature


class BobsDiscountFurnitureUSSpider(XMLFeedSpider):
    name = "bobs_discount_furniture_us"
    item_attributes = {
        "brand": "Bob's Discount Furniture",
        "brand_wikidata": "Q4931582",
    }
    allowed_domains = ["mybobs.com"]
    start_urls = ["https://api.mybobs.com/occ/v2/bobsspa/stores?pageSize=1000&fields=FULL"]
    iterator = "iternodes"
    itertag = "stores"
    custom_settings = {"ROBOTSTXT_OBEY": False}  # robots.txt at www.my[...] allows, but at api.* says not to scrape.

    def parse_node(self, response: Response, selector: Selector) -> Iterable[Feature]:
        node = selector  # Match upstream XMLFeedSpider keyword arguments
        if node.xpath(".//isComingSoon/text()").get() == "true":
            return
        if node.xpath(".//isStoreOpen/text()").get() == "false":
            return

        properties = {
            "ref": node.xpath(".//eccStoreId/text()").get(),
            "branch": node.xpath(".//displayName/text()").get(),
            "street_address": node.xpath(".//address/line1/text()").get(),
            "city": node.xpath(".//address/town/text()").get(),
            "state": node.xpath(".//address/region/isocodeShort/text()").get(),
            "postcode": node.xpath(".//address/postalCode/text()").get(),
            "country": node.xpath(".//address/country/isocode/text()").get(),
            "phone": node.xpath(".//address/phone/text()").get(),
            "lat": node.xpath(".//geoPoint/latitude/text()").get(),
            "lon": node.xpath(".//geoPoint/longitude/text()").get(),
        }

        url_path = node.xpath("./url/text()").get("")
        if url_path:
            properties["website"] = "https://www.mybobs.com" + url_path.strip().split("?")[0]

        oh = OpeningHours()
        oh.add_ranges_from_sap_xml(node)
        if oh:
            properties["opening_hours"] = oh

        apply_category(Categories.SHOP_FURNITURE, properties)

        yield Feature(**properties)
