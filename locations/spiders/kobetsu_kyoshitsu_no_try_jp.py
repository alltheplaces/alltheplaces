import re
from typing import Iterable

from scrapy.http import Response
from scrapy.spiders import SitemapSpider

from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class KobetsuKyoshitsuNoTryJPSpider(SitemapSpider, StructuredDataSpider):
    name = "kobetsu_kyoshitsu_no_try_jp"
    item_attributes = {"brand": "個別教室のトライ", "brand_wikidata": "Q11455435"}
    sitemap_urls = ["https://www.kobekyo.com/robots.txt"]
    sitemap_rules = [(r"/around/([^/]+/[^/]+)/$", "parse_sd")]
    wanted_types = ["LocalBusiness"]
    # The phone number is the head office's
    drop_attributes = {"image", "phone"}

    def post_process_item(self, item: Feature, response: Response, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item["branch"] = item.pop("name").removeprefix("個別教室のトライ ")
        item["postcode"] = ld_data["address"]["postalcode"]
        item["website"] = response.url
        item["lat"], item["lon"] = re.search(r"initialize\(([\d.]+), ([\d.]+),", response.text).groups()
        yield item
