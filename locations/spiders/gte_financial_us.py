from scrapy import Selector

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.hours import OpeningHours
from locations.json_blob_spider import JSONBlobSpider


class GteFinancialUSSpider(JSONBlobSpider):
    name = "gte_financial_us"
    item_attributes = {"brand": "GTE Financial", "brand_wikidata": "Q5514676"}
    # Every location is returned whatever the address
    start_urls = [
        "https://www.gtefinancial.org/about/overview/locations-and-atms/_jcr_content/root/container/container/container/container/locationfinder.findlocations.json?address=33624"
    ]
    locations_key = "Locations"
    name_is_branch = True

    def post_process_item(self, item, response, location):
        item["street_address"] = item.pop("street")
        item["ref"] = location["UrlName"]
        item["website"] = "https://www.gtefinancial.org/about/overview/locations-and-atms/" + location["UrlName"]
        if lobby := Selector(text=location["Hours"]).xpath('//p[starts-with(b, "Lobby")]/text()').get():
            item["opening_hours"] = OpeningHours()
            # "M-F 9AM-5PM", which the parser does not read as a day range
            item["opening_hours"].add_ranges_from_string(lobby.replace("M-F", "Mon-Fri"))
            apply_category(Categories.BANK, item)
            apply_yes_no(Extras.ATM, item, "ATM" in location["Services"])
        else:
            # Downtown Tampa has only a virtual teller lobby and an ATM
            apply_category(Categories.ATM, item)
        yield item
