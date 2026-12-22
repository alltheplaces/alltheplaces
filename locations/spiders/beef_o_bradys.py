import scrapy

from locations.categories import Extras, apply_yes_no
from locations.items import Feature, set_planned


class BeefOBradysSpider(scrapy.Spider):
    name = "beef_o_bradys"
    item_attributes = {"brand": "Beef O'Brady's", "brand_wikidata": "Q4879745"}
    allowed_domains = ["locationstogo.com"]

    start_urls = [
        "https://locationstogo.com/beefs/pinsNearestBeefs.ashx?lat1=32.475&lon1=-96.99&range=5000&fullbar=%25&partyroom=%25&catering=%25&breakfast=%25&onlineordering=%25&delivery=%25&type=zip+code++&term=76065",
    ]

    def parse(self, response):
        data = response.json()

        for place in data:
            properties = {
                "ref": place["storeID"],
                "branch": place["title"],
                "street_address": place["address"],
                "city": place["city"],
                "state": place["state"],
                "postcode": place["zip"],
                "lat": place["lat"],
                "lon": place["lng"],
                "phone": place["phone"],
                "website": "https://www.beefobradys.com/" + place["url"],
                "facebook": place["facebook"],
                "extras": {
                    "contact:fax": place["fax"],
                },
            }

            item = Feature(**properties)
            apply_yes_no(Extras.DELIVERY, item, bool(place["delivery"]))
            if item["branch"].endswith(" - Coming Soon"):
                item["branch"] = item["branch"].removesuffix(" - Coming Soon")
                set_planned(item)
            yield item
