import re

from scrapy.linkextractors import LinkExtractor
from scrapy.spiders import CrawlSpider, Rule

from locations.categories import Categories, apply_category
from locations.items import Feature


class AcrossPlazaJPSpider(CrawlSpider):
    name = "across_plaza_jp"
    item_attributes = {"operator": "大和ハウスリアルティマネジメント", "operator_wikidata": "Q11433467"}
    start_urls = ["https://acrossplaza.jp/"]
    rules = [Rule(LinkExtractor(allow=r"/facility/[^/]+\.html$"), callback="parse_facility")]

    def parse_facility(self, response):
        item = Feature()
        item["ref"] = item["website"] = response.url
        item["name"] = response.xpath('string(//div[@class="a-root-info-detail"]/h3)').get()
        item["addr_full"] = response.xpath('string(//div[@class="a-root-info-detail"]/p)').get()
        item["lon"], item["lat"] = re.search(r"!2d([-\d.]+)!3d([-\d.]+)", response.text).groups()
        apply_category(Categories.SHOP_MALL, item)
        yield item
