import re

from scrapy.spiders import SitemapSpider

from locations.hours import CLOSED_FR, DAYS_EN, OpeningHours
from locations.structured_data_spider import StructuredDataSpider


class GrainDeMaliceFRSpider(SitemapSpider, StructuredDataSpider):
    name = "grain_de_malice_fr"
    item_attributes = {"brand": "Grain de Malice", "brand_wikidata": "Q66757157"}
    sitemap_urls = ["https://www.graindemalice.fr/fr-fr/sitemap-old-boutiques.xml"]
    sitemap_rules = [(r"^https://boutiques\.graindemalice\.fr/[^/]+/[^/]+/[^/]+/[^/]+$", "parse_sd")]
    drop_attributes = {"image"}

    def pre_process_data(self, ld_data, **kwargs):
        oh = OpeningHours()
        for schedule in ld_data.pop("openingHours", []):
            # Times are written as "09h00-12h00", which the shared parser only reads as "09:00-12:00"
            oh.add_ranges_from_string(re.sub(r"(\d{2})h(\d{2})", r"\1:\2", schedule), days=DAYS_EN, closed=CLOSED_FR)
        ld_data["opening_hours"] = oh

    def post_process_item(self, item, response, ld_data, **kwargs):
        if match := re.fullmatch(r"https://www\.graindemalice\.fr/fr-fr/magasins/(\d+)/?", response.url):
            item["ref"] = match.group(1)
            item["opening_hours"] = ld_data["opening_hours"]
            item["branch"] = item.pop("name").removeprefix("Grain de Malice - ")
            yield item
