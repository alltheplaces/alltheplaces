from scrapy import Spider

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours
from locations.items import Feature


class BankaKombetareTregtareALSpider(Spider):
    name = "banka_kombetare_tregtare_al"
    item_attributes = {"brand": "Banka Kombëtare Tregtare", "brand_wikidata": "Q806702"}
    start_urls = ["https://www.bkt.com.al/bkt-backoffice/Exchanges/GetAtmList"]

    def parse(self, response, **kwargs):
        for location in response.json()["Data"]:
            item = Feature()
            item["ref"] = location["oid"].strip()
            item["name"] = location["unitName"]
            item["addr_full"] = location["unitAddress"]
            item["city"] = location["uniCity"]
            item["lat"] = location["unitCordNDec"]
            item["lon"] = location["unitCordEDec"]
            item["extras"]["fax"] = location["fax"]

            if location["unitType"] == "B":
                apply_category(Categories.BANK, item)
            elif location["unitType"] == "A":
                apply_category(Categories.ATM, item)

            hours = location["workingHours"]
            if hours == "24/7":
                item["opening_hours"] = hours
            else:
                hours = hours.replace("E hënë – E premte", "Mo-Fr").replace("Cdo ditë", "Mo-Su")
                hours = hours.replace("E shtunë", "; Sa").replace("E dielë Pushim", "; Su closed")
                item["opening_hours"] = OpeningHours()
                item["opening_hours"].add_ranges_from_string(hours)
            yield item
