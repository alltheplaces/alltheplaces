from typing import Any
from urllib.parse import urljoin

import scrapy
from scrapy import Selector
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.pipelines.address_clean_up import merge_address_lines


class JohnstonesDecoratingCentreSpider(scrapy.Spider):
    name = "johnstones_decorating_centre"
    item_attributes = {"brand": "Johnstone's", "brand_wikidata": "Q121742106"}
    start_urls = ["https://www.johnstonesdc.com/StoreLocator/AjaxStores"]

    def parse(self, response: Response, **kwargs: Any) -> Any:
        for store in response.json()["markers"]:
            data = Selector(text=store["popupHTML"])
            item = Feature()
            item["branch"] = data.xpath("//h5/text()").get()
            item["addr_full"] = merge_address_lines(data.css(".address-holder address span::text").getall())
            item["lat"], item["lon"] = store["location"]
            item["ref"] = store["id"]

            sel = Selector(text=store["card"])
            item["website"] = urljoin(
                "https://www.johnstonesdc.com", sel.xpath('//a[text() = "Shop detail"]/@href').get()
            )
            apply_category(Categories.SHOP_PAINT, item)
            yield item
