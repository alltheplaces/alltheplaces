from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.structured_data_spider import StructuredDataSpider, clean_facebook


class ZadigEtVoltaireSpider(SitemapSpider, StructuredDataSpider):
    name = "zadig_et_voltaire"
    item_attributes = {
        "brand": "Zadig & Voltaire",
        "brand_wikidata": "Q3574548",
    }
    sitemap_urls = ["https://storelocator.zadig-et-voltaire.com/us/sitemap.xml"]
    sitemap_rules = [
        (r"/us/.*[0-9]+$", "parse_sd"),
    ]
    drop_attributes = ["twitter"]

    def post_process_item(self, item, response, ld_data, **kwargs):
        apply_category(Categories.SHOP_CLOTHES, item)
        item["branch"] = (
            (item.pop("name", "") or "")
            .removeprefix("Zadig&Voltaire ")
            .removeprefix("Zadig & Voltaire ")
            .removeprefix("- ")
        )

        if clean_facebook(item.get("facebook")) == "https://www.facebook.com/zadigvoltaire":
            item["facebook"] = None

        if country := item.get("country"):
            locale = "uk" if country == "GB" else country.lower()
            if website := response.xpath('//link[@rel="alternate"][@hreflang=$locale]/@href', locale=locale).get():
                item["website"] = website

        yield item
