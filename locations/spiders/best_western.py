import json
from typing import Iterator

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.items import Feature
from locations.playwright_spider import PlaywrightSpider
from locations.settings import DEFAULT_PLAYWRIGHT_SETTINGS
from locations.user_agents import BROWSER_DEFAULT


class BestWesternSpider(SitemapSpider, PlaywrightSpider):
    name = "best_western"

    BRANDS_MAPPING = {
        "ADEN": ("Aiden", "Q135247220"),
        "BEST": ("Best Western", "Q830334"),
        "BWSC": ("BW Signature Collection", "Q135249021"),
        "EXRE": ("Executive Residency", "Q135249087"),
        "GLO": ("Glo", "Q135249046"),
        "PLUS": ("Best Western Plus", "Q38623383"),
        "PRMR": ("Best Western Premier", "Q135248460"),
        "PMCL": ("BW Premier Collection", "Q135248830"),
        "SSH": ("SureStay", "Q135246628"),
        "SSSC": ("SureStay Collection", "Q135246644"),
        "SSPL": ("SureStay Plus", "Q135246640"),
        "SSES": ("SureStay Studio", "Q135246687"),
        "SUH": ("Sure Hotel", "Q135246628"),
        "SUPL": ("Sure Hotel", "Q135246628"),  # Sure Hotel Plus
        "SUSC": ("Sure Hotel Collection", "Q135246644"),
        "SUES": ("Sure Hotel Studio", "Q135246687"),
        "SADI": ("Sadie", None),
        "VIB": ("Vib", "Q135249054"),
        "WHDI": ("WorldHotels", "Q135246666"),  # WorldHotels Distinctive
        "WHEL": ("WorldHotels", "Q135246666"),  # WorldHotels Elite
        "WHLX": ("WorldHotels", "Q135246666"),  # WorldHotels Luxury
        "WHCC": ("WorldHotels", "Q135246666"),  # WorldHotels Crafted
        "HMBW": ("@HOME", "Q135249100"),
    }

    sitemap_urls = ["https://www.bestwestern.com/sitemap-en-us-hotel-details-overview.xml"]
    sitemap_rules = [
        (r"/en-us/book/hotel/[-\w]+/[-\w]+/\d+$", "parse_hotel"),
    ]
    custom_settings = DEFAULT_PLAYWRIGHT_SETTINGS | {
        "ROBOTSTXT_OBEY": False,
        "USER_AGENT": BROWSER_DEFAULT,
        "DOWNLOAD_DELAY": 4,
    }

    def parse_hotel(self, response: TextResponse) -> Iterator[Feature]:
        hotel_details = response.xpath('//script[@id="hotel-details-spa-json"]/text()').get()
        if not hotel_details:
            return

        hotel = json.loads(hotel_details)["hotel"]
        summary = hotel["summary"]
        brand = self.BRANDS_MAPPING.get(summary["resortCategory"])
        if not brand:
            self.crawler.stats.inc_value(f"{self.name}/unmapped_brand/{summary['resortCategory']}")
            brand = (None, None)

        item = DictParser.parse(summary)
        item["brand"], item["brand_wikidata"] = brand
        item["street_address"] = summary["address1"]
        item["website"] = response.url
        item["ref"] = summary["resort"]
        item["extras"]["fax"] = summary["faxNumber"]

        try:
            image_id = hotel["images"][0]["id"].rsplit(".", 1)[0]
            item["image"] = f"https://images.bwhhotels.com/is/image/BWHPROD/{image_id}?$XL$"
        except (KeyError, IndexError):
            pass

        apply_category(Categories.HOTEL, item)

        yield item
