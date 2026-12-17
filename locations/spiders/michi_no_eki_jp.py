from scrapy.linkextractors import LinkExtractor
from scrapy.spiders import CrawlSpider, Rule

from locations.categories import Categories, apply_category
from locations.google_url import extract_google_position
from locations.items import Feature


class MichiNoEkiJPSpider(CrawlSpider):
    name = "michi_no_eki_jp"
    item_attributes = {"brand": "道の駅", "brand_wikidata": "Q1187691", "name": "道の駅"}
    allowed_domains = ["www.michi-no-eki.jp"]
    start_urls = ["https://www.michi-no-eki.jp/stations/search/all/all/all"]
    rules = [Rule(LinkExtractor(allow=r"/stations/views/\d+$"), callback="parse_station")]

    def parse_station(self, response):
        info = {
            row.xpath("normalize-space(dt)").get(): row.xpath("normalize-space(dd)").get()
            for row in response.css("div.info dl")
        }
        item = Feature()
        item["ref"] = response.url.rsplit("/", 1)[1]
        item["website"] = response.url
        item["branch"] = info["道の駅名"]
        item["postcode"], item["addr_full"] = info["所在地"].split(" ", 1)
        item["phone"] = info.get("TEL")
        extract_google_position(item, response)
        apply_category(Categories.HIGHWAY_SERVICES, item)
        yield item
