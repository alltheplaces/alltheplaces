import re

from scrapy.linkextractors import LinkExtractor
from scrapy.spiders import CrawlSpider, Rule

from locations.categories import Categories, apply_category
from locations.google_url import extract_google_position
from locations.hours import CLOSED_IT, DAYS_IT, DELIMITERS_IT, NAMED_DAY_RANGES_IT, OpeningHours
from locations.items import Feature


class VisottoITSpider(CrawlSpider):
    name = "visotto_it"
    start_urls = ["https://www.supermercativisotto.it/punti-vendita"]
    rules = [Rule(LinkExtractor(allow=r"/punti-vendita/[^/]+$"), callback="parse_store")]

    def parse_store(self, response):
        store = response.xpath('//div[@class="vs-spotlight"]')
        item = Feature()
        item["ref"] = item["website"] = response.url
        # "SuperVisotto Ceggia", "IperVisotto Budoia"
        item["name"], item["branch"] = store.xpath(".//strong/text()").get().split(" ", 1)
        item["brand"] = item["name"]
        item["addr_full"] = store.xpath(".//strong/following::p[1]/text()").get()
        item["phone"] = store.xpath('.//text()[starts-with(normalize-space(), "Tel.")]').get()
        extract_google_position(item, store)

        item["opening_hours"] = OpeningHours()
        for line in store.xpath(
            './/span[text()="ORARIO"]/following::p[ancestor::div[@class="vs-spotlight"]]/text()'
        ).getall():
            # Skip one-off holiday hours such as "Domenica 06/12 08:30-13:00"
            if not re.search(r"\d\d/\d\d ", line):
                item["opening_hours"].add_ranges_from_string(
                    line, days=DAYS_IT, named_day_ranges=NAMED_DAY_RANGES_IT, delimiters=DELIMITERS_IT, closed=CLOSED_IT
                )
        apply_category(Categories.SHOP_SUPERMARKET, item)
        yield item
