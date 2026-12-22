import re
from typing import Iterable

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.beaumanoir import BeaumanoirSpider

POP_UP = re.compile(r"pop[- ]?up|[ée]ph[ée]m[èe]re|ef[íi]mer", re.IGNORECASE)


class CacheCacheSpider(BeaumanoirSpider):
    name = "cache_cache"
    item_attributes = {"brand": "Cache Cache", "brand_wikidata": "Q63064086", "name": "Cache Cache"}
    start_urls = [
        "https://www.cache-cache.fr/on/demandware.store/Sites-CCH_FR_SFRA-Site/fr_FR/Stores-FindStores?lat=46.6&long=2.4&radius=20000&showMap=false"
    ]
    # Cloudflare challenges plain requests, and Camoufox from CI IPs.
    requires_proxy = "FR"

    def include_store(self, store: dict) -> bool:
        # The locator also lists multi-brand Vib's shops.
        if store["custom"]["BMNR_libBrand"] != "CACHE CACHE":
            return False
        if POP_UP.search(" ".join(filter(None, [store["name"], store["address1"], store["address2"]]))):
            self.logger.info(f"Skipping pop-up store {store['ID']}: {store['name']}")
            return False
        return True

    def post_process_feature(self, item: Feature, feature: dict) -> Iterable[Feature]:
        if not item.get("phone") or not re.search(r"/magasins-[^/]+-\d+\.html$", item["website"] or ""):
            # Pop-ups seen so far have neither a phone nor a regular store page.
            self.logger.warning(f"Store {item['ref']} ({item['branch']}) lacks a phone or store page")
        # Spanish store pages are empty (their Stores-Detail include returns HTTP 500).
        if item.get("country") == "ES":
            item["branch"] = re.sub(r"\s*-\s*ES$", "", item["branch"])
            del item["website"]

        # NSI's Cache Cache entry doesn't cover Spain.
        apply_category(Categories.SHOP_CLOTHES, item)
        yield item
