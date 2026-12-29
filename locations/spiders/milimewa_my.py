from locations.spiders.the_store_my import TheStoreMYSpider


class MilimewaMYSpider(TheStoreMYSpider):
    name = "milimewa_my"
    item_attributes = {"brand": "Milimewa", "brand_wikidata": "Q125449813"}
    allowed_domains = ["www.tstore.com.my"]
    start_urls = ["https://www.tstore.com.my/milimewa.php"]
