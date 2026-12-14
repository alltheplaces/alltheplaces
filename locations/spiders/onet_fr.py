from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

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
        yield item
