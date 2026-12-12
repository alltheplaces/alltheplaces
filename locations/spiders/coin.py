from locations.categories import Categories, apply_category
from locations.json_blob_spider import JSONBlobSpider


class CoinSpider(JSONBlobSpider):
    name = "coin"
    STORE_TYPES = {
        "COIN": {"brand": "Coin", "brand_wikidata": "Q1107215"},
        "COINOutlet": {"brand": "Coin", "brand_wikidata": "Q1107215"},
        "COINCASA": {"brand": "Coincasa", "brand_wikidata": "Q1107215"},
        "COINCASAOutlet": {"brand": "Coincasa", "brand_wikidata": "Q1107215"},
        "COINEXCELSIOR": {"brand": "Coin Excelsior", "brand_wikidata": "Q1107215"},
    }
    STORE_CATS = {
        "COIN": Categories.SHOP_DEPARTMENT_STORE,
        "COINOutlet": Categories.SHOP_DEPARTMENT_STORE,
        "COINCASA": Categories.SHOP_INTERIOR_DECORATION,
        "COINCASAOutlet": Categories.SHOP_INTERIOR_DECORATION,
        "COINEXCELSIOR": Categories.SHOP_DEPARTMENT_STORE,
    }
    start_urls = [
        "https://www.coin.it/on/demandware.store/Sites-coin_eu-Site/it_IT/Stores-FindStores?latmin=-45&latmax=80&lngmin=-180&lngmax=180"
    ]
    locations_key = "stores"
    # Countries with their own English-language section on coin.it (e.g. /en-fr/).
    # Other countries only have the Italian /it-it/ pages.
    LOCAL_SITES = set("AT BE BG CY CZ DE DK EE ES FI FR GR HR HU IE LT LU LV MT NL PL PT RO SE SI SK".split())

    def post_process_item(self, item, response, location):
        item["website"] = location.get("detailPage")
        if item["website"] and (country := location.get("countryCode")) in self.LOCAL_SITES:
            item["website"] = item["website"].replace("/it-it/", f"/en-{country.lower()}/")
        store_type = location["storeType"]
        if brand_info := self.STORE_TYPES.get(store_type):
            item.update(brand_info)
            apply_category(self.STORE_CATS.get(store_type), item)
            yield item
        else:
            self.logger.error(f"unknown store type: {store_type}")
