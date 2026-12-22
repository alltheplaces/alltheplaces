import re
from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.hours import DAYS_FR, OpeningHours, day_range, sanitise_day
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class LocakaseFRSpider(SitemapSpider, StructuredDataSpider):
    name = "locakase_fr"
    item_attributes = {"brand": "Locakase", "brand_wikidata": "Q141525976", "name": "Locakase"}
    sitemap_urls = ["https://www.locakase.fr/sitemap.xml"]
    sitemap_rules = [(r"/garde-meuble-[^/]+/box-stockage-[^/]+$", "parse_sd")]
    wanted_types = ["SelfStorage"]
    # The Geneva centre is marked as FR, so let the reverse geocoder set the country
    drop_attributes = {"image", "country"}
    skip_auto_cc_spider_name = True
    skip_auto_cc_domain = True
    name_is_branch = True

    def pre_process_data(self, ld_data: dict, **kwargs) -> None:
        # Reims and Lens list days as objects the parser can't read; use the page hours like the other centres
        ld_data.pop("openingHoursSpecification", None)

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item["ref"] = item["website"] = ld_data["url"]
        # The geo in the structured data is off for some centres; the page map has the right position,
        # with its variable names swapped
        item["lon"], item["lat"] = re.search(
            r"var latitude = ([-\d.]+)\s*var longitude = ([-\d.]+)", response.text
        ).groups()

        cf_email = bytes.fromhex(response.xpath("//@data-cfemail").get())
        item["email"] = bytes(b ^ cf_email[0] for b in cf_email[1:]).decode()

        # Free text like "Le lundi et mardi de 9h à 12h et de 14h à 18h Le samedi de 9h à 12h"
        hours = response.xpath(
            'string(//div[contains(text(), "Horaires d\'ouverture")]/following-sibling::div[1])'
        ).get()
        oh = OpeningHours()
        days, new_days, word_before = [], True, None
        for word, start_h, start_m, end_h, end_m in re.findall(
            r"([^\W\d]+)|(\d{1,2})\s*h?\s*(\d\d)?\s*(?:à|-)\s*(\d{1,2})\s*h\s*(\d\d)?", hours, flags=re.IGNORECASE
        ):
            if day := sanitise_day(word, DAYS_FR):
                if word_before == "au":
                    days += day_range(days[-1], day)[1:]
                else:
                    days = [day] if new_days else days + [day]
                new_days = False
            elif start_h:
                oh.add_days_range(days, f"{start_h}:{start_m or '00'}", f"{end_h}:{end_m or '00'}")
                new_days = True
            word_before = word.lower()
        item["opening_hours"] = oh

        apply_category(Categories.SHOP_STORAGE_RENTAL, item)
        yield item
