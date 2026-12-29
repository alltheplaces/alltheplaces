from typing import Iterable

from scrapy import Selector
from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider

BRANDS = {
    "es-es": {"brand": "VivaGym", "brand_wikidata": "Q123378009"},
    "pt-pt": {"brand": "VivaGym", "brand_wikidata": "Q129425164"},
}


class VivagymESPTSpider(SitemapSpider, StructuredDataSpider):
    name = "vivagym_es_pt"
    sitemap_urls = ["https://www.vivagym.com/es-es/sitemap.xml", "https://www.vivagym.com/pt-pt/sitemap.xml"]
    sitemap_follow = [r"sitemap-vg_gym"]
    sitemap_rules = [(r"/(?:gimnasios|ginasios)/.+/$", "parse_sd")]
    wanted_types = ["ExerciseGym"]
    drop_attributes = {"facebook", "twitter"}

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        if "Próxima apertura" in item["name"]:
            return
        item.update(BRANDS[response.url.split("/")[3]])
        item["branch"] = item.pop("name").removeprefix("VivaGym ")
        apply_category(Categories.GYM, item)
        yield item

    def extract_amenity_features(self, item: Feature | dict, selector: Selector, ld_item: dict) -> None:
        features = {f["name"] for f in ld_item.get("amenityFeature", []) if f.get("value")}
        apply_yes_no(Extras.SHOWERS, item, bool(features & {"Duchas", "Duches"}))
        apply_yes_no(Extras.PARKING, item, bool(features & {"Parking gratuito", "Estacionamento grátis"}))
