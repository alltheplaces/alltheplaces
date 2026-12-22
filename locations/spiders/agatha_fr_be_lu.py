from collections import Counter
from typing import Iterable

from scrapy.http import Response, TextResponse

from locations.categories import Categories, apply_category
from locations.hours import DAYS_FROM_SUNDAY, OpeningHours
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider
from locations.pipelines.address_clean_up import merge_address_lines

# Partner resellers that are chains in their own right and have an NSI entry.
PARTNER_CHAIN_BRANDS = {"JULIEN D'ORCEL": ("Julien d'Orcel", "Q62497463")}


class AgathaFRBELUSpider(JSONBlobSpider):
    name = "agatha_fr_be_lu"
    start_urls = [
        "https://www.agatha.fr/on/demandware.store/Sites-AG-FR-Site/fr_FR/Stores-FindStores?lat=46.6&long=2.4&radius=20000&showMap=false"
    ]
    locations_key = "stores"
    name_is_branch = True
    custom_settings = {"ROBOTSTXT_OBEY": False}

    def extract_json(self, response: TextResponse) -> list[dict]:
        stores = response.json()[self.locations_key]
        partner_names = [s["name"].removeprefix("Partenaire AGATHA - ") for s in stores if s["type"] == "PARTENAIRE"]
        self.partner_chains = {n for n, count in Counter(partner_names).items() if count > 1}
        return stores

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        item["ref"] = feature["ID"]
        item["street_address"] = merge_address_lines([feature["address1"], feature["address2"]])
        item["postcode"] = feature["postalCode"]
        item["country"] = feature["countryCode"]
        item["website"] = response.urljoin(feature["storeDetailURL"])
        oh = OpeningHours()
        for day_of_week, schedule in enumerate(feature["storeOpeningHours"]["formattedSchedules"]):
            if schedule is None:
                oh.set_closed(DAYS_FROM_SUNDAY[day_of_week])
                continue
            oh.add_range(
                DAYS_FROM_SUNDAY[day_of_week],
                f'{schedule["openingHour"]}:{schedule["openingMinutes"]}',
                f'{schedule["closingHour"]}:{schedule["closingMinutes"]}',
            )
        item["opening_hours"] = oh
        apply_category(Categories.SHOP_JEWELRY, item)
        if feature["type"] == "PARTENAIRE":
            partner = feature["name"].removeprefix("Partenaire AGATHA - ")
            item["name"] = partner
            item.pop("branch", None)
            if partner in self.partner_chains and (brand := PARTNER_CHAIN_BRANDS.get(partner.upper())):
                item["name"], item["brand"], item["brand_wikidata"] = brand[0], brand[0], brand[1]
        else:
            item["name"] = "Agatha"
            item["brand"] = "Agatha"
            item["brand_wikidata"] = "Q105064006"
        yield item
