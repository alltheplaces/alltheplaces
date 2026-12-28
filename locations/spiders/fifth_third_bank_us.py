from typing import Iterable

from scrapy import Selector
from scrapy.http import TextResponse
from scrapy.linkextractors import LinkExtractor
from scrapy.spiders import CrawlSpider, Rule

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.hours import DAYS
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class FifthThirdBankUSSpider(CrawlSpider, StructuredDataSpider):
    name = "fifth_third_bank_us"
    item_attributes = {
        "brand": "Fifth Third Bank",
        "brand_wikidata": "Q1411810",
    }
    allowed_domains = [
        "53.com",
    ]
    start_urls = [
        "https://locations.53.com",
    ]
    rules = [
        Rule(LinkExtractor(restrict_xpaths='//*[@class="Directory-listItem"]')),
        Rule(LinkExtractor(allow=r"/\w+/[^/]+\.html", restrict_xpaths='//*[@class="Directory-listItem"]')),
        Rule(
            LinkExtractor(
                allow=r"/\w+/[^/]+/[^/]+\.html",
                restrict_xpaths='//*[@class="Directory-listTeaser Directory-listTeaser--noBorder"]',
            ),
            callback="parse_sd",
        ),
    ]
    name_is_branch = True
    search_for_phone = False
    search_for_twitter = False
    search_for_facebook = False

    def pre_process_data(self, ld_data: dict, **kwargs) -> None:
        # Drive-up and holiday hours have a description, lobby hours don't.
        ld_data["openingHoursSpecification"] = [
            rule for rule in ld_data.get("openingHoursSpecification", []) if "description" not in rule
        ]

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item["lat"] = response.xpath("//@data-lat").get()
        item["lon"] = response.xpath("//@data-lng").get()
        if hours := item["opening_hours"]:
            # The JSON-LD leaves out the days that the page shows as closed.
            hours.set_closed([day for day in DAYS if day not in hours.day_hours])
        apply_category(Categories.BANK, item)
        yield item

    def extract_amenity_features(self, item: Feature | dict, selector: Selector, ld_item: dict) -> None:
        features = [feature["name"] for feature in ld_item.get("amenityFeature", [])]
        apply_yes_no(Extras.ATM, item, "ATM" in features)
        apply_yes_no(Extras.DRIVE_THROUGH, item, "Drive-through" in features)
