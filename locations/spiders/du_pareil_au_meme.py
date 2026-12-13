from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.structured_data_spider import StructuredDataSpider


class DuPareilAuMemeSpider(SitemapSpider, StructuredDataSpider):
    name = "du_pareil_au_meme"
    item_attributes = {"brand": "Du Pareil au Même", "brand_wikidata": "Q3040318"}
    sitemap_urls = ["https://boutiques.dpam.com/sitemap_pois.xml"]
    wanted_types = ["ClothingStore"]
    sitemap_rules = [
        (r"/fr/(?!italie-IT)\w+-\w\w/(\d+)/du-pareil-au-meme-[^/]+/details$", "parse_sd"),
        (r"/it/italia-IT/(\d+)/du-pareil-au-meme-[^/]+/details$", "parse_sd"),
    ]
    drop_attributes = ["image", "facebook"]

    def post_process_item(self, item, response, ld_data, **kwargs):
        item["branch"] = item.pop("name", "").removeprefix("Du Pareil au même ")
        apply_category(Categories.SHOP_CLOTHES, item)
        yield item
