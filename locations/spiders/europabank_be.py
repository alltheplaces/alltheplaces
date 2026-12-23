from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.hours import DAYS, OpeningHours
from locations.json_blob_spider import JSONBlobSpider


class EuropabankBESpider(JSONBlobSpider):
    name = "europabank_be"
    item_attributes = {"brand": "Europabank", "brand_wikidata": "Q2134017"}
    start_urls = ["https://www.europabank.be/WebBackendAPI/v1/public/offices"]

    def post_process_item(self, item, response, location):
        item["branch"] = location["kantoorNaam"]
        item["ref"] = location["kantoorNummer"]
        item["street_address"] = location["kantoorAdres"]
        item["city"] = location["kantoorStad"]
        item["postcode"] = str(location["kantoorPostNr"])
        item["phone"] = location["kantoorTelNr"]
        item["email"] = location["kantoorEmail"]
        item["website"] = f'https://www.europabank.be/nl/onze-kantoren/{location["url"]}'
        apply_yes_no(Extras.ATM, item, location["kantoorAutomaat"])
        apply_category(Categories.BANK, item)
        item["opening_hours"] = OpeningHours()
        for day, hours in zip(DAYS, location["uren"]):
            intervals = [interval.split("-") for interval in hours.split() if interval != "00:00-00:00"]
            if intervals:
                for start, end in intervals:
                    item["opening_hours"].add_range(day, start, end)
            else:
                item["opening_hours"].set_closed(day)
        yield item
