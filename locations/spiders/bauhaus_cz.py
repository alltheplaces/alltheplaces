from scrapy.linkextractors import LinkExtractor
from scrapy.spiders import CrawlSpider, Rule

from locations.categories import Categories, apply_category
from locations.hours import DAYS_CZ, OpeningHours
from locations.spiders.bauhaus_ch import BAUHAUS_SHARED_ATTRIBUTES
from locations.structured_data_spider import StructuredDataSpider


class BauhausCZSpider(CrawlSpider, StructuredDataSpider):
    name = "bauhaus_cz"
    item_attributes = BAUHAUS_SHARED_ATTRIBUTES
    start_urls = ["https://www.bauhaus.cz/odborna-centra/"]
    rules = [Rule(LinkExtractor(allow=r"/odborna-centra/[^/]+$"), callback="parse_sd")]
    drop_attributes = {"email", "facebook"}

    def post_process_item(self, item, response, ld_data, **kwargs):
        # "Liberec | bauhaus.cz"
        item["branch"] = response.xpath("//title/text()").get().split(" | ")[0]
        item["website"] = response.url
        item["opening_hours"] = OpeningHours()
        item["opening_hours"].add_ranges_from_string(
            " ".join(response.xpath('//p[@class="store-hours"]/span//text()').getall()), days=DAYS_CZ
        )
        apply_category(Categories.SHOP_DOITYOURSELF, item)
        yield item
