from scrapy.linkextractors import LinkExtractor
from scrapy.spiders import CrawlSpider, Rule

from locations.categories import Categories, apply_category
from locations.structured_data_spider import StructuredDataSpider


class SalaunHolidaysFRSpider(CrawlSpider, StructuredDataSpider):
    name = "salaun_holidays_fr"
    requires_proxy = True
    allowed_domains = ["agences.salaun-holidays.com"]
    start_urls = ["https://agences.salaun-holidays.com/fr"]
    wanted_types = ["TravelAgency"]
    rules = [
        Rule(LinkExtractor(allow=r"/fr\?page=\d+$"), follow=True),
        Rule(
            LinkExtractor(allow=r"/fr/[^/]+/[^/]+/[^/]+/[^/]+-(\d+)$"),
            callback="parse_sd",
        ),
    ]
    drop_attributes = {"twitter", "facebook"}

    def post_process_item(self, item, response, ld_data):
        apply_category(Categories.SHOP_TRAVEL_AGENCY, item)
        if item.get("image", "").startswith("https://images.salaun-holidays.com/"):
            item.pop("image")
        if "/salaun-holidays-" in response.url:
            item["brand"] = "Salaün Holidays"
            item["brand_wikidata"] = "Q121096308"
            item["branch"] = (item.get("name") or "").removeprefix("Salaün Holidays ").strip()
        yield item
