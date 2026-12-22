import json
import re

from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.linked_data_parser import LinkedDataParser

BRANDS = {
    "americinn": ["AmericInn", "Q4742493"],
    "baymont": ["Baymont", "Q4874634"],
    "caesars-rewards": ["Caesars Rewards", None],
    "days-inn": ["Days Inn", "Q1047239"],
    "dazzler": ["Dazzler", None],
    "dolce": ["Dolce Hotels and Resorts", "Q28402655"],
    "echo-suites": ["ECHO Suites", None],
    "esplendor": ["Esplendor by Wyndham", None],
    "hawthorn-extended-stay": ["Hawthorn Suites", "Q5685511"],
    "hojo": ["Howard Johnson", "Q5919997"],
    "laquinta": ["La Quinta Inn", "Q6464734"],
    "microtel": ["Microtel Inn & Suites", "Q6840402"],
    "ramada": ["Ramada", "Q1502859"],
    "registry-collection": ["Registry Collection", None],
    "super-8": ["Super 8", "Q5364003"],
    "trademark": ["Trademark Collection", "Q112144846"],
    "travelodge": ["Travelodge", "Q7836087"],
    "tryp": ["TRYP", "Q6153452"],
    "vienna-house": ["Vienna House", "Q2523363"],
    "wingate": ["Wingate", "Q8025144"],
    "wyndham-alltra": ["Wyndham Alltra", None],
    "wyndham-garden": ["Wyndham Garden", "Q112144847"],
    "wyndham-grand": ["Wyndham Grand", "Q112144849"],
    "wyndham-vacations": ["Wyndham Vacation Clubs", "Q112144845"],
    "wyndham": ["Wyndham", "Q8040120"],
}


class WyndhamSpider(SitemapSpider):
    name = "wyndham"
    allowed_domains = ["www.wyndhamhotels.com"]
    sitemap_urls = ["https://www.wyndhamhotels.com/sitemap.xml"]
    sitemap_follow = [r"\/content\/wyndham\.sitemap\.\w+-en-us-sitemap\.xml$"]
    sitemap_rules = [(r"https:\/\/www\.wyndhamhotels\.com\/([-\w]+)\/([-\w]+)\/([-\w]+)$", "parse_property")]
    custom_settings = {"REDIRECT_ENABLED": False}
    drop_attributes = {"image"}

    def parse_property(self, response):
        ld = LinkedDataParser.find_linked_data(response, "Hotel")

        # Brand pages such as /<brand>/about-us/... carry a Hotel block without an identifier
        if ld is None or "identifier" not in ld:
            return

        item = LinkedDataParser.parse_ld(ld)
        item["ref"] = ld["identifier"]
        location = json.loads(
            response.xpath(
                '//div[@data-react="wyndham/components/molecules/propertylocationcard"]/@data-react-props'
            ).get()
        )
        item["lat"] = location["latitude"]
        item["lon"] = location["longitude"]

        brand_id = re.match(self.sitemap_rules[0][0], response.url).group(1)

        if brand := BRANDS.get(brand_id):
            item["brand"] = brand[0]
            item["brand_wikidata"] = brand[1]
        else:
            item["brand"] = brand_id
            self.crawler.stats.inc_value(f"atp/wyndham/unknown_brand/{brand_id}")

        if brand_id == "super-8":
            apply_category(Categories.MOTEL, item)
        else:
            apply_category(Categories.HOTEL, item)

        return item
