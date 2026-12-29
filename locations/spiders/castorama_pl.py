from typing import Any

from scrapy.http import Response
from scrapy.linkextractors import LinkExtractor
from scrapy.spiders import CrawlSpider, Rule

from locations.categories import Categories, apply_category
from locations.google_url import extract_google_position
from locations.hours import DAYS_PL, OpeningHours, sanitise_day
from locations.items import Feature
from locations.pipelines.address_clean_up import merge_address_lines


class CastoramaPLSpider(CrawlSpider):
    name = "castorama_pl"
    item_attributes = {"name": "Castorama", "brand": "Castorama", "brand_wikidata": "Q966971"}
    start_urls = ["https://www.castorama.pl/informacje/sklepy"]
    rules = [Rule(LinkExtractor(allow=[r"/sklepy/[-\w]+.html$"]), callback="parse")]

    def parse(self, response: Response, **kwargs: Any) -> Any:
        item = Feature()
        item["branch"] = response.xpath("//h1/text()").get("").removeprefix("Castorama ")
        *street, locality = response.xpath("//address//text()[normalize-space()]").getall()
        item["street_address"] = merge_address_lines(street)
        item["postcode"], item["city"] = locality.split(None, 1)
        item["phone"] = response.xpath('//*[contains(@href,"tel:")]//text()').get()
        item["ref"] = item["website"] = response.url
        extract_google_position(item, response)
        apply_category(Categories.SHOP_HARDWARE, item)
        oh = OpeningHours()
        for day_time in response.xpath('//*[@data-testid="store-hours-table"]//dl//div'):
            day = sanitise_day(day_time.xpath(".//dt/text()").get(), DAYS_PL)
            time = day_time.xpath(".//dd").xpath("normalize-space()").get()
            if time == "Zamknięte":
                oh.set_closed(day)
            else:
                open_time, close_time = time.split(" - ")
                oh.add_range(day=day, open_time=open_time, close_time=close_time)
            item["opening_hours"] = oh
        yield item
