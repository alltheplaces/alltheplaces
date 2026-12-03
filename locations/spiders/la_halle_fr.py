from locations.storefinders.beaumanoir import BeaumanoirSpider
from locations.user_agents import FIREFOX_LATEST


class LaHalleFRSpider(BeaumanoirSpider):
    name = "la_halle_fr"
    item_attributes = {"brand": "La Halle", "brand_wikidata": "Q100728296", "name": "La Halle"}
    start_urls = [
        "https://www.lahalle.com/on/demandware.store/Sites-LHA_FR_SFRA-Site/fr_FR/Stores-FindStores?showMap=true&lat=48.85349504454055&long=2.3483914659676657&radius=10000"
    ]
    needs_json_request = True
    requires_proxy = True
    # Not extended from the base settings, which stop this User-Agent from reaching Zyte.
    custom_settings = {"ROBOTSTXT_OBEY": False, "USER_AGENT": FIREFOX_LATEST}

    def include_store(self, store: dict) -> bool:
        return True
