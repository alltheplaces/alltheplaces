import re
from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours
from locations.items import Feature, set_temporarily_closed


class UnitySGSpider(SitemapSpider):
    name = "unity_sg"
    item_attributes = {"brand": "Unity Pharmacy", "brand_wikidata": "Q123381910", "name": "Unity Pharmacy"}
    sitemap_urls = ["https://unity.com.sg/breezy_map_locations-sitemap.xml"]
    sitemap_rules = [(r"/store/", "parse")]
    # robots.txt asks for a 10 second crawl delay
    custom_settings = {"DOWNLOAD_DELAY": 10, "CONCURRENT_REQUESTS": 1}

    def parse(self, response: TextResponse, **kwargs) -> Iterable[Feature]:
        item = Feature()
        item["ref"] = item["website"] = response.url
        item["lat"] = response.xpath("//*[@data-latitude]/@data-latitude").get()
        item["lon"] = response.xpath("//*[@data-longitude]/@data-longitude").get()
        item["addr_full"] = response.xpath('//*[@class="breezy-map-single-location"]/p[1]/text()').get()

        branch = response.xpath("//h1/text()").get()
        if "inside fairprice" in branch.lower():
            item["located_in"] = "NTUC FairPrice"
            item["located_in_wikidata"] = "Q6955519"
        if "temporarily closed" in branch.lower():
            set_temporarily_closed(item)
        item["branch"] = re.sub(r"\s*\((?:inside fairprice|temporarily closed)[^)]*\)", "", branch, flags=re.I)

        text = " ".join(response.xpath('//*[@class="breezy-map-description"]//text()').getall()).replace("\xa0", " ")
        try:
            if hours := re.search(r"Opening Hours:(.+?)(?:Pharmacist|Contact|$)", text):
                hours = hours.group(1).lower().replace("24 hours", "00:00-24:00")
                if not re.search(r"mon|tue|wed|thu|fri|sat|sun", hours):
                    hours = f"mon-sun {hours}"
                if not item.get("opening_hours"):
                    item["opening_hours"] = OpeningHours()
                    item["opening_hours"].add_ranges_from_string(hours)
        except Exception as e:
            self.logger.warning(f"Failed to parse hours: {e}")
        if phone := re.search(r"Contact\s*(?:Tel:)?\s*([\d\s;/]+)", text):
            item["phone"] = phone.group(1).replace("/", ";").strip()

        if response.xpath('//p[strong[contains(text(), "Vending Machines")]]/text()').get("").strip() == "Yes":
            apply_category(Categories.VENDING_MACHINE, item)
        else:
            apply_category(Categories.PHARMACY, item)
        yield item
