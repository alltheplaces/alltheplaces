from typing import AsyncIterator, Iterable

from scrapy.http import Request, Response

from locations.categories import Categories, Clothes, apply_category, apply_clothes
from locations.geo import country_iseadgg_centroids
from locations.hours import DAYS, OpeningHours
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider
from locations.user_agents import BROWSER_DEFAULT


class ZaraSpider(JSONBlobSpider):
    name = "zara"
    item_attributes = {"brand": "Zara", "brand_wikidata": "Q147662"}
    # Country site and language, from https://www.zara.com/sitemaps/sitemap-index.xml.gz.
    # Each site only returns its own country's stores.
    countries = {
        "ad": "es",
        "ae": "en",
        "al": "sq",
        "am": "en",
        "ao": "pt",
        "ar": "es",
        "at": "de",
        "au": "en",
        "az": "en",
        "ba": "hr",
        "be": "fr",
        "bg": "bg",
        "bh": "ar",
        "br": "pt",
        "by": "ru",
        "ca": "en",
        "ch": "de",
        "cl": "es",
        "cn": "zh",
        "co": "es",
        "cr": "es",
        "cy": "en",
        "cz": "cs",
        "de": "de",
        "dk": "da",
        "do": "es",
        "dz": "fr",
        "ec": "es",
        "ee": "et",
        "eg": "en",
        "es": "en",
        "fi": "fi",
        "fr": "fr",
        "ge": "en",
        "gr": "el",
        "gt": "es",
        "hk": "zt",
        "hn": "es",
        "hr": "hr",
        "hu": "en",
        "id": "id",
        "ie": "en",
        "il": "he",
        "in": "en",
        "is": "en",
        "it": "it",
        "jo": "ar",
        "jp": "ja",
        "kr": "ko",
        "kw": "ar",
        "kz": "ru",
        "lb": "en",
        "lt": "lt",
        "lu": "fr",
        "lv": "lv",
        "ma": "fr",
        "mc": "fr",
        "me": "sr",
        "mk": "en",
        "mo": "zt",
        "mt": "en",
        "mx": "en",
        "my": "en",
        "ni": "es",
        "nl": "nl",
        "no": "no",
        "nz": "en",
        "om": "ar",
        "pa": "es",
        "pe": "es",
        "ph": "en",
        "pl": "pl",
        "pr": "es",
        "pt": "pt",
        "py": "es",
        "qa": "ar",
        "ro": "ro",
        "rs": "sr",
        "sa": "en",
        "se": "sv",
        "sg": "en",
        "si": "sl",
        "sk": "sk",
        "sv": "es",
        "th": "en",
        "tn": "fr",
        "tr": "en",
        "tw": "zt",
        "ua": "uk",
        "uk": "en",
        "us": "en",
        "uy": "es",
        "ve": "es",
        "vn": "vi",
        "xk": "sq",
        "za": "en",
    }
    custom_settings = {
        "ROBOTSTXT_OBEY": False,
        "USER_AGENT": BROWSER_DEFAULT,
        "DEFAULT_REQUEST_HEADERS": {
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Connection": "keep-alive",
            "Referer": "https://www.zara.com/uk/en/z-stores-st1404.html?v1=2418845",
        },
    }

    async def start(self) -> AsyncIterator[Request]:
        for country, language in self.countries.items():
            domain = "www.zara.cn" if country == "cn" else "www.zara.com"
            # A search returns at most 100 stores, and a radius over 1000 km is rejected.
            for lat, lon in country_iseadgg_centroids("gb" if country == "uk" else country, 458):
                yield Request(
                    f"https://{domain}/{country}/{language}/stores-locator/extended/search?lat={lat}&lng={lon}&isDonationOnly=false&showOnlyPickup=false&showStoresCapacity=false&radius=1000&ajax=true"
                )

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        item["branch"] = item.pop("name")
        apply_category(Categories.SHOP_CLOTHES, item)
        if "Woman" in feature.get("sections", []):
            apply_clothes([Clothes.WOMEN], item)
        if "Man" in feature.get("sections", []):
            apply_clothes([Clothes.MEN], item)
        if "Kids" in feature.get("sections", []):
            apply_clothes([Clothes.CHILDREN], item)
        item["street_address"] = " ".join(feature["addressLines"])
        if feature["phones"]:
            item["phone"] = feature["phones"][0]
        if "commercialName" in feature:
            item["branch"] = feature["commercialName"].removeprefix("ZARA ")
        item["opening_hours"] = OpeningHours()
        for day in feature["openingHours"]:
            for interval in day["openingHoursInterval"]:
                item["opening_hours"].add_range(DAYS[day["weekDay"] - 1], interval["openTime"], interval["closeTime"])
        yield item
