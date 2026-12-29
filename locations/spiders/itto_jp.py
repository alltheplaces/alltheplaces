from typing import Any, Iterable

from scrapy.http import Response
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature


class IttoJPSpider(SitemapSpider):
    name = "itto_jp"
    item_attributes = {"brand": "ITTO個別指導学院", "brand_wikidata": "Q11224411"}
    allowed_domains = ["www.itto.jp"]
    sitemap_urls = ["https://www.itto.jp/sitemap.xml"]
    sitemap_rules = [(r"/schools/(?!lp/)[a-z_]+/[a-z0-9_]+/[a-z0-9_]+\.s?html$", "parse")]

    def parse(self, response: Response, **kwargs: Any) -> Iterable[Feature]:
        # Area index pages and some campaign pages of new schools have no address
        if not (address := response.xpath("//script").re_first(r'var l_add="([^"]+)"')):
            return
        item = Feature()
        # Schools in different areas can share a file name
        item["ref"] = "/".join(response.url.split("/")[-2:]).split(".")[0]
        item["branch"] = response.xpath("//title/text()").get().split("｜")[0]
        item["addr_full"] = address
        item["phone"] = response.xpath('//meta[@name="Description"]/@content').re_first(r"TEL：([\d-]+)")
        item["website"] = response.url
        apply_category(Categories.PREP_SCHOOL, item)
        yield item
