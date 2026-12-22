import re
from collections.abc import Iterable
from urllib.parse import urlparse

from scrapy.http import Response
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.hours import DAYS_FR, DELIMITERS_FR, NAMED_DAY_RANGES_EN, OpeningHours
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class IllicoTravauxFRSpider(SitemapSpider, StructuredDataSpider):
    name = "illico_travaux_fr"
    item_attributes = {"brand": "illiCO travaux", "brand_wikidata": "Q109039334"}
    drop_attributes = {"image"}
    allowed_domains = ["www.illico-travaux.com"]
    sitemap_urls = ["https://www.illico-travaux.com/agence-sitemap.xml"]
    sitemap_rules = [(r"/agence/[^/]+/$", "parse_sd")]
    wanted_types = ["HomeAndConstructionBusiness"]

    def post_process_item(self, item: Feature, response: Response, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item["ref"] = urlparse(item["website"]).path.rstrip("/").split("/")[-1]
        item["branch"] = item.pop("name").removeprefix("illiCO travaux ")
        hours_text = " ".join(response.xpath("//p[contains(., 'joignables')]/text()").getall())
        hours_text = re.sub(r"(\d{1,2})h(\d{2})?", lambda m: f"{int(m.group(1)):02d}:{m.group(2) or '00'}", hours_text)
        hours_text = re.sub(r"\bde (?=\d)", "", hours_text).replace(" et ", " / ")
        oh = OpeningHours()
        oh.add_ranges_from_string(
            hours_text, days=DAYS_FR, named_day_ranges=NAMED_DAY_RANGES_EN, delimiters=DELIMITERS_FR
        )
        item["opening_hours"] = oh
        apply_category(Categories.OFFICE_CONSTRUCTION_COMPANY, item)
        yield item
