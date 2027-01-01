import re

import chompjs
from scrapy.http import Response
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.hours import CLOSED_IT, DAYS_IT, DELIMITERS_IT, OpeningHours
from locations.items import set_temporarily_closed


class SiConTeITSpider(SitemapSpider):
    name = "si_con_te_it"
    item_attributes = {"name": "Sì con te", "brand": "Sì con te", "brand_wikidata": "Q118442109"}
    allowed_domains = ["www.siconte.it"]
    sitemap_urls = ["https://www.siconte.it/sitemap.xml"]
    sitemap_follow = [r"/wpsl_stores-sitemap\.xml$"]
    sitemap_rules = [(r"/punti-vendita/[^/]+/$", "parse")]
    requires_proxy = "IT"

    def parse(self, response: Response, **kwargs):
        location = chompjs.parse_js_object(response.text[response.text.index("wpslMap_0") :])["locations"][0]
        item = DictParser.parse(location)
        item["street_address"] = item.pop("addr_full")
        item["branch"] = re.sub(r"^(Market|Supermercato|Superstore) ", "", location["store"])
        item["website"] = response.url
        apply_category(Categories.SHOP_SUPERMARKET, item)

        item["postcode"] = response.xpath("//h6[normalize-space()='INDIRIZZO']/following-sibling::p//text()").re_first(
            r"\b\d{5}\b", item["postcode"]
        )
        item["phone"] = response.xpath("//h6[normalize-space()='TELEFONO']/following-sibling::p[1]//text()").get()

        hours = " ".join(response.xpath("//h6[normalize-space()='ORARI']/following-sibling::p//text()").getall())
        if "Temporaneamente chiuso" in hours:
            set_temporarily_closed(item)
        else:
            hours = hours.replace("|", ",").replace("20:0 ", "20:00 ")
            if " Sabato " in hours:
                hours = hours.replace("a sabato ", "a venerdì ")
            item["opening_hours"] = OpeningHours()
            item["opening_hours"].add_ranges_from_string(
                hours, days=DAYS_IT, delimiters=DELIMITERS_IT, closed=CLOSED_IT
            )

        yield item
