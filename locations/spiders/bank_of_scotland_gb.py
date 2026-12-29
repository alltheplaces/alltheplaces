import re

from scrapy.http import Response
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.items import Feature
from locations.spiders.halifax_gb import HalifaxGBSpider
from locations.spiders.lloyds_bank_gb import LloydsBankGBSpider
from locations.structured_data_spider import StructuredDataSpider

BANK_OF_SCOTLAND = {"brand": "Bank of Scotland", "brand_wikidata": "Q627381"}


class BankOfScotlandGBSpider(SitemapSpider, StructuredDataSpider):
    name = "bank_of_scotland_gb"
    sitemap_urls = ["https://branches.bankofscotland.co.uk/sitemap.xml"]
    sitemap_rules = [(r"https:\/\/branches\.bankofscotland\.co\.uk\/[-\w]+\/([-\/'\w]+)$", "parse_sd")]
    drop_attributes = {"image"}
    time_format = "%H.%M"
    search_for_facebook = False
    search_for_twitter = False

    def extract_amenity_features(self, item: Feature, response: Response, ld_item: dict):
        amenities = [s.get("name") for s in (ld_item.get("amenityFeature") or [])]

        apply_yes_no(Extras.WIFI, item, "Wi-Fi" in amenities)
        apply_yes_no(Extras.WHEELCHAIR, item, "Wheelchair access" in amenities)
        apply_yes_no(Extras.CASH_IN, item, "Paying-in machine" in amenities)

        has_atm = any(re.search(r"cashpoint|cash machine", name or "", re.IGNORECASE) for name in amenities)
        apply_yes_no(Extras.ATM, item, has_atm)

    def post_process_item(self, item: Feature, response: Response, ld_data: dict, **kwargs):
        if item["name"].startswith("Bank of Scotland ") or item["name"].endswith(" Bank of Scotland"):
            item["name"] = item["name"].removeprefix("Bank of Scotland ").removesuffix("Bank of Scotland ")
            item.update(BANK_OF_SCOTLAND)
        elif item["name"].startswith("Halifax "):
            item["name"] = item["name"].removeprefix("Halifax ")
            item.update(HalifaxGBSpider.item_attributes)
        elif item["name"].startswith("Lloyds Bank "):
            item["name"] = item["name"].removeprefix("Lloyds Bank ")
            item.update(LloydsBankGBSpider.item_attributes)

        if (
            item["name"].startswith("Cash In & Out Machine ")
            or item["name"].startswith("Cash In and Out Machine ")
            or item["name"].startswith("Cash In and Out Machines ")
        ):
            item["located_in"] = (
                item.pop("name")
                .removeprefix("Cash In & Out Machine ")
                .removeprefix("Cash In and Out Machine ")
                .removeprefix("Cash In and Out Machines ")
            )
            apply_category(Categories.ATM, item)
        elif item["name"].startswith("Cash machine "):
            item["name"] = None
            apply_category(Categories.ATM, item)
        elif item["name"].startswith("Community Banker "):
            return  # Banking Hub/Community Centre
        else:
            item["branch"] = item.pop("name")
            apply_category(Categories.BANK, item)

        yield item
