import json
import re
from typing import Any

from scrapy.http import Response
from scrapy.spiders import SitemapSpider

from locations.dict_parser import DictParser
from locations.hours import DAYS_FR, OpeningHours
from locations.pipelines.address_clean_up import merge_address_lines


class BricoBELUSpider(SitemapSpider):
    name = "brico_be_lu"
    item_attributes = {"brand": "Brico", "brand_wikidata": "Q2510786"}
    sitemap_urls = ["https://www.brico.be/fr/store/sitemap.xml"]

    def parse(self, response: Response, **kwargs: Any) -> Any:
        if data := re.search(
            r"preLoadedStoreData\"\s*:\s*({.*}),\"address",
            response.xpath('//*[contains(text(),"markers")]/text()').get(),
        ):
            raw_data = json.loads(data.group(1))
            item = DictParser.parse(raw_data)
            item.pop("name")
            item["ref"] = item["website"] = response.url
            item["branch"] = raw_data["displayName"]
            item["street_address"] = merge_address_lines([raw_data["address"]["line2"], raw_data["address"]["line1"]])
            oh = OpeningHours()
            oh.add_ranges_from_sap_dict(raw_data, day_priority=[DAYS_FR])
            if oh:
                item["opening_hours"] = oh

            yield item
