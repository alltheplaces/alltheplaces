from typing import Iterable

from scrapy.http import TextResponse
from scrapy.linkextractors import LinkExtractor
from scrapy.spiders import CrawlSpider, Rule

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours, sanitise_day
from locations.items import Feature
from locations.pipelines.address_clean_up import merge_address_lines
from locations.pipelines.extract_gb_postcode import extract_gb_postcode


class WarrensBakeryGBSpider(CrawlSpider):
    name = "warrens_bakery_gb"
    item_attributes = {"brand": "Warrens Bakery", "brand_wikidata": "Q7970646"}
    allowed_domains = ["warrensbakery.co.uk"]
    start_urls = ["https://warrensbakery.co.uk/find-our-stores/"]
    rules = [Rule(LinkExtractor(allow=r"/store/"), callback="parse_item")]

    def parse_item(self, response: TextResponse) -> Iterable[Feature]:
        item = Feature()
        item["ref"] = response.url.rstrip("/").split("/")[-1]
        item["website"] = response.url
        item["lat"] = response.css(".marker::attr(data-lat)").get()
        item["lon"] = response.css(".marker::attr(data-lng)").get()
        item["branch"] = response.xpath("//h1/text()").get().strip()

        lines = [line.strip() for line in response.xpath("//address//text()").getall() if line.strip()]
        item["postcode"] = extract_gb_postcode(" ".join(lines))
        if item["postcode"] not in lines[-1]:
            item["phone"] = lines.pop()
        lines[-1] = lines[-1].replace(item["postcode"], "").strip(" ,")
        if not lines[-1]:
            lines.pop()
        item["addr_full"] = merge_address_lines(lines)

        oh = OpeningHours()
        for row in response.xpath("//table//tr"):
            day, open_time, close_time = (cell.strip() for cell in row.xpath("./td/text()").getall())
            if open_time == "CLOSED":
                oh.set_closed(sanitise_day(day.strip(":")))
            else:
                oh.add_range(sanitise_day(day.strip(":")), open_time, close_time, time_format=["%H:%M", "%H.%M"])
        if oh:
            item["opening_hours"] = oh

        apply_category(Categories.SHOP_BAKERY, item)
        yield item
