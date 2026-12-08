import re
from typing import AsyncIterator, Iterable

from scrapy import Request

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.beaumanoir import BeaumanoirSpider

# Store pages also exist on the Belgian and Swiss sites, in each local language.
LOCALISED_PATHS = {
    "BE": {"fr": "/fr_be/magasins-", "nl": "/nl_be/boetiek-"},
    "CH": {"fr": "/fr_ch/magasins-", "de": "/de_ch/magasins-"},
}


class CarollSpider(BeaumanoirSpider):
    name = "caroll"
    item_attributes = {"brand": "Caroll", "brand_wikidata": "Q63063871", "name": "Caroll"}
    start_urls = [
        "https://www.caroll.com/on/demandware.store/Sites-CRL_FR_SFRA-Site/fr_FR/Stores-FindStores?lat=46.6&long=2.4&radius=20000&showMap=false"
    ]

    async def start(self) -> AsyncIterator[Request]:
        # Cloudflare bans Zyte's httpResponseBody here; only browserHtml gets through.
        yield Request(self.start_urls[0], meta={"zyte_api": {"browserHtml": True, "geolocation": "FR"}})

    def include_store(self, store: dict) -> bool:
        # Department store corners and multi-brand Sarenza Studio shops are out of scope.
        return store["custom"]["BMNR_Type"] != "Grands Magasins and MarketPlace" and not store["custom"]["BMNR_Multi"]

    def post_process_feature(self, item: Feature, feature: dict) -> Iterable[Feature]:
        item["branch"] = re.sub(r"^caroll\s+", "", item["branch"], flags=re.IGNORECASE)
        # Store pages without a slug (Portugal, Luxembourg, Monaco...) are empty shells.
        if re.search(r"/magasins-.+-\d+\.html$", item["website"]):
            if paths := LOCALISED_PATHS.get(item.get("country")):
                for language, path in paths.items():
                    item["extras"][f"website:{language}"] = item["website"].replace("/fr_fr/magasins-", path)
                item["website"] = item["extras"]["website:fr"]
        else:
            del item["website"]

        # NSI's Caroll entry doesn't cover Belgium, Luxembourg or Monaco.
        apply_category(Categories.SHOP_CLOTHES, item)
        yield item
