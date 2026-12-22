from locations.spiders.freightliner_au import FreightlinerAUSpider


class FusoAUSpider(FreightlinerAUSpider):
    name = "fuso_au"
    item_attributes = {"brand": "Fuso", "brand_wikidata": "Q1190247"}
    start_urls = ["https://www.fuso.com.au/api/dealerlocator/dealerships"]
