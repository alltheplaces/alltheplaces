from locations.items import set_planned
from locations.storefinders.yext_answers import YextAnswersSpider


class DominosPizzaUSSpider(YextAnswersSpider):
    name = "dominos_pizza_us"
    item_attributes = {"brand": "Domino's", "brand_wikidata": "Q839466"}
    endpoint = "https://prod-cdn.us.yextapis.com/v2/accounts/me/search/vertical/query"
    experience_key = "locator"
    api_key = "db579cbf33dcf239cfae2d4466f5ce59"

    def parse_item(self, location, item):
        item["website"] = location.get("c_pagesURL")
        if item["website"] == "https://pizza.dominos.com/new-york/new-york/61-ninth-avenue":
            return  # "Test Location"

        item["extras"].pop("website:menu", None)
        if item["name"].endswith(" - Coming Soon"):
            item["name"] = item["name"].removesuffix(" - Coming Soon")
            set_planned(item)

        yield item
