import reverse_geocoder
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.country_utils import CountryUtils
from locations.structured_data_spider import StructuredDataSpider
from locations.user_agents import BROWSER_DEFAULT


class BestWesternFRSpider(SitemapSpider, StructuredDataSpider):
    # Sitemap is worldwide; France-only filter here, the global best_western spider is left as-is.
    name = "best_western_fr"
    item_attributes = {"brand": "Best Western", "brand_wikidata": "Q830334"}
    sitemap_urls = ["https://www.bestwestern.fr/sitemaphotels.xml"]
    sitemap_rules = [(r"/hotel-.+-(\d+)$", "parse")]
    wanted_types = ["Hotel"]
    search_for_amenity_features = False
    country_utils = CountryUtils()
    custom_settings = {"USER_AGENT": BROWSER_DEFAULT, "ROBOTSTXT_OBEY": False}

    BRAND_WIKIDATA = {
        "Best Western": "Q830334",
        "Best Western Plus": "Q38623383",
        "Best Western Premier": "Q135248460",
        "BW Signature Collection": "Q135249021",
        "BW Premier Collection": "Q135248830",
        "Executive Residency": "Q135249087",
        "Glo": "Q135249046",
        "Vib": "Q135249054",
        "Aiden": "Q135247220",
        "@HOME": "Q135249100",
        "WorldHotels": "Q135246666",
        "Sure Hotel": "Q135246628",
        "Sure Hotel Collection": "Q135246644",
        "Sure Hotel Studio": "Q135246687",
        "SureStay": "Q135246628",
        "SureStay Plus": "Q135246640",
        "SureStay Collection": "Q135246644",
        "SureStay Studio": "Q135246687",
    }

    def post_process_item(self, item, response, ld_data, **kwargs):
        # addressCountry is localized on bestwestern.fr, so fall back to coordinates.
        country = self.country_utils.to_iso_alpha2_country_code(item.get("country"))
        if not country and item.get("lat") and item.get("lon"):
            country = reverse_geocoder.get((item["lat"], item["lon"]), mode=1, verbose=False)["cc"]
        if country != "FR":
            return
        item["country"] = country
        item["ref"] = response.url.rsplit("-", 1)[-1]
        brand = ld_data.get("brand")
        if isinstance(brand, dict):
            brand = brand.get("name")
        if brand in self.BRAND_WIKIDATA:
            item["brand"] = brand
            item["brand_wikidata"] = self.BRAND_WIKIDATA[brand]
        apply_category(Categories.HOTEL, item)
        yield item
