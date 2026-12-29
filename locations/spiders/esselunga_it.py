from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.hours import DAYS, OpeningHours
from locations.items import Feature, set_closed
from locations.json_blob_spider import JSONBlobSpider


class EsselungaITSpider(JSONBlobSpider):
    name = "esselunga_it"
    item_attributes = {"brand": "Esselunga", "brand_wikidata": "Q1059636"}
    start_urls = ["https://www.esselunga.it/services/istituzionale35/all-stores.json"]
    locations_key = "stores"

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        item["ref"] = feature["abbrev"]
        item["extras"]["start_date"] = feature["openingDate"].split(" ", 1)[0]

        item["branch"] = feature["description"] or ""
        if item["branch"].lower().startswith("laesse"):
            item["name"] = "La Esse"
            item["branch"] = item["branch"].split(" ", 1)[1]
        else:
            item["name"] = None
            item["branch"] = item["branch"].removeprefix("Esselunga di ")

        item["opening_hours"] = OpeningHours()
        for rule in feature.get("openingHours"):
            item["opening_hours"].add_range(DAYS[rule["weekDay"]], rule["opening"], rule["closing"])

        if feature["closed"] is True:
            set_closed(item)

        services = {service["name"] for service in feature.get("services", [])}
        apply_yes_no(Extras.DELIVERY, item, "Consegna a Domicilio" in services)
        apply_yes_no(Extras.SELF_CHECKOUT, item, "Casse Self Checkout" in services)
        apply_yes_no(Extras.ATM, item, "Sportello Bancomat" in services)
        apply_yes_no(Extras.PARKING, item, bool(services & {"Parcheggio Coperto", "Parcheggio Scoperto"}))
        apply_category(Categories.SHOP_SUPERMARKET, item)

        yield item
