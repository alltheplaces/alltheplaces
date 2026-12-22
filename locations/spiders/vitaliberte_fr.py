import re
from typing import Iterable

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import DAYS, OpeningHours
from locations.items import Feature
from locations.pipelines.address_clean_up import clean_address


class VitaliberteFRSpider(Spider):
    name = "vitaliberte_fr"
    item_attributes = {"brand": "Vita Liberté", "brand_wikidata": "Q120304528"}
    start_urls = ["https://www.vitaliberte.fr/salles-de-sport/"]

    def parse(self, response: Response) -> Iterable[Feature]:
        for location in response.xpath('//div[@data-localisation="all"]//div[@class="club-card"]'):
            item = Feature()
            item["ref"] = location.xpath('.//h3[@class="club-title"]/a/@href').get().rstrip("/").rsplit("/", 1)[-1]
            item["branch"] = location.xpath('normalize-space(.//h3[@class="club-title"])').get()
            item["website"] = location.xpath('.//a[@class="see-more"]/@href').get()
            item["image"] = location.xpath('.//div[@class="club-image"]/img/@data-src').get()
            item["phone"] = location.xpath('normalize-space(.//div[contains(@class, "club-phone")])').get()

            item["addr_full"] = clean_address(
                location.xpath('.//div[contains(@class, "club-address")]/span/text()').get().splitlines()
            )

            hours = location.xpath('normalize-space(.//div[contains(@class, "club-hours")])').get()
            if "7j/7" in hours and (m := re.search(r"(\d+)h à (\d+)h", hours)):
                item["opening_hours"] = OpeningHours()
                item["opening_hours"].add_days_range(DAYS, f"{m.group(1)}:00", f"{m.group(2)}:00")
            else:
                self.logger.warning(f"Failed to parse hours: {hours}")

            apply_category(Categories.GYM, item)
            yield item
