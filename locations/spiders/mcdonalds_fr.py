import re

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.spiders.mcdonalds import McdonaldsSpider
from locations.storefinders.woosmap import WoosmapSpider


class McdonaldsFRSpider(WoosmapSpider):
    name = "mcdonalds_fr"
    item_attributes = McdonaldsSpider.item_attributes
    key = "woos-77bec2e5-8f40-35ba-b483-67df0d5401be"
    origin = "https://www.mcdonalds.fr"

    @staticmethod
    def is_placeholder_phone(phone: str) -> bool:
        # Some stores carry placeholder numbers with an all-zero subscriber
        # number, such as "0200000000" (+33 2 00 00 00 00).
        return len(re.sub(r"\D", "", phone).rstrip("0")) <= 3

    def parse_item(self, item, feature, **kwargs):
        if item.get("phone") and self.is_placeholder_phone(item["phone"]):
            item.pop("phone")
        item["website"] = (
            f'https://www.mcdonalds.fr/restaurants{feature["properties"]["contact"]["website"]}/{feature["properties"]["store_id"]}'
        )
        item["postcode"] = feature["properties"]["user_properties"]["displayPostCode"]
        item["extras"]["check_date"] = feature["properties"]["last_updated"]
        item["branch"] = item.pop("name").title()

        apply_yes_no(Extras.DELIVERY, item, "mcdelivery" in feature["properties"]["tags"])
        apply_yes_no(Extras.DRIVE_THROUGH, item, "mcdrive" in feature["properties"]["tags"])
        apply_yes_no(Extras.INDOOR_SEATING, item, "table-service" in feature["properties"]["tags"])
        apply_yes_no(Extras.TAKEAWAY, item, "take-away" in feature["properties"]["tags"])
        apply_yes_no(Extras.SELF_CHECKOUT, item, "terminal" in feature["properties"]["tags"])
        apply_yes_no(Extras.OUTDOOR_SEATING, item, "terrace" in feature["properties"]["tags"])
        apply_yes_no(Extras.WIFI, item, "wireless" in feature["properties"]["tags"])

        if "mccafe" in feature["properties"]["tags"]:
            mccafe = item.deepcopy()
            mccafe["ref"] = "{}-mccafe".format(item["ref"])
            mccafe["brand"] = "McCafé"
            mccafe["brand_wikidata"] = "Q3114287"
            apply_category(Categories.CAFE, mccafe)
            yield mccafe

        apply_category(Categories.FAST_FOOD, item)

        yield item
