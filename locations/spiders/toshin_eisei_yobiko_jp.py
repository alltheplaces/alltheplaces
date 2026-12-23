from typing import Any, Iterable
from urllib.parse import parse_qs, urlparse

from pyproj import Transformer
from scrapy import Request, Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.items import Feature

# Tokyo (EPSG:4301) -> WGS 84 (EPSG:4326) via EPSG:15484 (Tokyo to WGS 84 (108)).
TOKYO_TO_WGS84 = Transformer.from_pipeline("EPSG:15484")


class ToshinEiseiYobikoJPSpider(Spider):
    name = "toshin_eisei_yobiko_jp"
    requires_proxy = True
    item_attributes = {"brand": "東進衛星予備校", "brand_wikidata": "Q11528412"}
    allowed_domains = ["www.toshin.com"]
    start_urls = ["https://www.toshin.com/es/map/"]

    def parse(self, response: Response, **kwargs: Any) -> Iterable[Request]:
        yield from response.follow_all(
            response.xpath('//a[contains(@href, "school.php?pref=")]'), self.parse_prefecture
        )

    def parse_prefecture(self, response: Response) -> Iterable[Request]:
        for row in response.xpath('//tr[@class="kousha-row"][.//a[contains(@href, "/es/map/")]]'):
            item = Feature()
            item["website"] = row.xpath('.//a[contains(@href, "/es/map/")]/@href').get()
            item["ref"] = item["website"].rsplit("/", 1)[1].split(".")[0]
            item["branch"] = row.xpath("./td[1]/a[1]/text()").get().strip().removeprefix("東進衛星予備校")
            postcode, item["addr_full"] = row.xpath("./td[2]/text()").get().split(maxsplit=1)
            item["postcode"] = postcode.removeprefix("〒")
            yield response.follow(item["website"], self.parse_school, cb_kwargs={"item": item})

    def parse_school(self, response: Response, item: Feature) -> Iterable[Feature]:
        if src := response.xpath('//iframe[contains(@src, "iframe_map.php")]/@src').get():
            query = parse_qs(urlparse(src).query)
            # x and y are Tokyo datum coordinates in milliseconds of arc
            item["lat"], item["lon"] = TOKYO_TO_WGS84.transform(
                float(query["y"][0]) / 3600000, float(query["x"][0]) / 3600000
            )
        apply_category(Categories.PREP_SCHOOL, item)
        yield item
