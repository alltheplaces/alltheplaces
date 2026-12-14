from typing import Any, Iterable

from scrapy.http import Response
from scrapy.spiders import SitemapSpider

from locations.hours import DAYS_JP, OpeningHours
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class SuperSportsXebioJPSpider(SitemapSpider, StructuredDataSpider):
    name = "super_sports_xebio_jp"
    item_attributes = {"brand_wikidata": "Q11314961"}
    allowed_domains = ["store.supersports.com"]
    sitemap_urls = ["https://store.supersports.com/sitemap.xml"]
    sitemap_rules = [(r"^https://store\.supersports\.com/n?\d+$", "parse_sd")]
    wanted_types = ["SportingGoodsStore"]
    drop_attributes = {"facebook", "image"}

    def pre_process_data(self, ld_data: dict, **kwargs) -> None:
        # Coordinates and phone sit in the nested "location" Place
        ld_data["geo"] = ld_data["location"]["geo"]
        ld_data["telephone"] = ld_data["location"]["telephone"]

    def post_process_item(self, item: Feature, response: Response, ld_data: dict, **kwargs: Any) -> Iterable[Feature]:
        if "閉店" in item["name"]:
            return
        item["ref"] = response.url.rsplit("/", 1)[1]
        item["branch"] = item.pop("name").removeprefix("スーパースポーツゼビオ").strip()

        oh = OpeningHours()
        for row in response.xpath('//div[@class="HoursTable-row"]'):
            day_text = row.xpath('./span[@class="HoursTable-day"]/text()').get()
            if day_text not in DAYS_JP:  # one-off dated rows (e.g. "12/18/2026") in a second table
                continue
            day = DAYS_JP[day_text]
            for interval in row.xpath('.//span[@class="HoursTable-interval"]/text()').getall():
                if "～" in interval:
                    oh.add_range(day, *interval.split("～"))
        item["opening_hours"] = oh

        yield item
