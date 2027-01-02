from urllib.parse import unquote

from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours
from locations.items import Feature

# Store pages link to every locale version. Use the locale of the store's country
# (the site's default language for multi-language countries); Andorran stores
# are published on the Spanish site.
COUNTRY_LOCALES = {
    "AND": "es-es",
    "BE": "nl-be",
    "CH": "de-ch",
    "CZ": "cs-cz",
    "DE": "de-de",
    "ES": "es-es",
    "FR": "fr-fr",
    "LU": "fr-lu",
    "NL": "nl-nl",
    "PL": "pl-pl",
    "PT": "pt-pt",
}
# The English addressCountry text has some country names swapped, whereas the
# directions link ends with the store's country code (or name for a few stores).
COUNTRY_ALIASES = {"España": "ES", "France": "FR", "Luxemburg": "LU"}


class MisterMinitSpider(SitemapSpider):
    name = "mister_minit"
    item_attributes = {"brand": "Mister Minit", "brand_wikidata": "Q1939269"}
    allowed_domains = ["misterminit.eu"]
    sitemap_urls = ["https://misterminit.eu/sitemap.xml"]
    sitemap_rules = [(r"/shops/(?!p\d+$)[^/]+$", "parse_item")]

    def parse_item(self, response):
        item = Feature()
        item["ref"] = response.url
        item["name"] = response.xpath("//h1[@itemprop='name']/text()").get()
        item["lat"] = response.css("#map-small::attr(data-lat)").get()
        item["lon"] = response.css("#map-small::attr(data-lng)").get()
        item["street_address"] = response.xpath("//span[@itemprop='streetAddress']/text()").get()
        item["postcode"] = response.xpath("//span[@itemprop='postalCode']/text()").get()
        item["city"] = response.xpath("//span[@itemprop='addressLocality']/text()").get()
        item["phone"] = response.xpath("//a[@itemprop='telephone']/@href").get()
        item["website"] = self.get_localized_website(response) or response.url
        for image in response.css("img.lazyload::attr(data-src)").getall():
            image = unquote(image.removeprefix("https://cdn-misterminit-eu.cloud.glue.be/")).split("?", 1)[0]
            if "/volumes/general/" in image and "default-shop-photo" not in image and "/services/" not in image:
                item["image"] = image
                break
        oh = OpeningHours()
        for hours in response.xpath("//meta[@itemprop='openingHours']/@content").getall():
            oh.add_ranges_from_string(hours.replace("|", " "))
        item["opening_hours"] = oh
        apply_category(Categories.SHOP_LOCKSMITH, item)
        yield item

    def get_localized_website(self, response):
        daddr = response.xpath("//a[contains(@href, 'maps.google.com?daddr=')]/@href").get()
        if not daddr:
            return None
        country = unquote(daddr.rsplit("+", 1)[-1])
        locale = COUNTRY_LOCALES.get(COUNTRY_ALIASES.get(country, country))
        if not locale:
            return None
        return response.xpath(f'//link[@rel="alternate"][@hreflang="{locale}"]/@href').get()
