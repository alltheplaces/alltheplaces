import re
from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.hours import DAYS_FR, DELIMITERS_FR, OpeningHours
from locations.items import Feature
from locations.pipelines.address_clean_up import merge_address_lines
from locations.structured_data_spider import StructuredDataSpider


class OnetFRSpider(SitemapSpider, StructuredDataSpider):
    name = "onet_fr"
    item_attributes = {"brand": "Onet", "brand_wikidata": "Q3352707"}
    sitemap_urls = ["https://www.onet.fr/at_biz_dir-sitemap.xml"]
    # Only the cleaning agencies; Onet's security, logistics and nuclear services agencies are other trades
    sitemap_rules = [(r"/agences/onet-proprete-et-services-", "parse_sd")]
    wanted_types = ["LocalBusiness"]

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item["branch"] = item.pop("name").removeprefix("Onet Propreté et Services ")
        # The structured data links to the generic cleaning services page
        item["website"] = response.url
        item["addr_full"] = merge_address_lines(
            response.xpath('//span[contains(@class, "dashicons-location")]/following-sibling::div[1]/text()').getall()
        )
        item["phone"] = response.xpath('//a[@class="tracked-phone-link"]/@href').get()
        # "Du lundi au vendredi De 8h à 12h et de 14h à 17h" or "Du lundi au vendredi 09:00-12:00 / 14:00-18:00"
        hours = " ".join(response.xpath('//h2[text()="Horaires d\'ouverture"]/following-sibling::div//text()').getall())
        hours = re.sub(r"(\d{1,2})h(\d{2})?", lambda m: f"{m[1]}:{m[2] or '00'}", hours)
        item["opening_hours"] = OpeningHours()
        item["opening_hours"].add_ranges_from_string(
            re.sub(r"\b(?:et )?de\b", "", hours, flags=re.IGNORECASE), days=DAYS_FR, delimiters=DELIMITERS_FR
        )
        yield item
