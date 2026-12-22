from locations.categories import Categories
from locations.spiders.freightliner_au import FreightlinerAUSpider


class MercedesBenzTrucksAUSpider(FreightlinerAUSpider):
    name = "mercedes_benz_trucks_au"
    item_attributes = {"brand": "Mercedes-Benz Trucks", "brand_wikidata": "Q36008"}
    start_urls = ["https://dealer-locator.mercedes-benz-trucks.com.au/api/dealerlocator/dealerships"]
    SERVICE_CATEGORIES = FreightlinerAUSpider.SERVICE_CATEGORIES | {"Used Vehicles Sales": Categories.SHOP_TRUCK}
