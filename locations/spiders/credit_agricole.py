import json

from scrapy import Request
from scrapy.http import Response

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.structured_data_spider import StructuredDataSpider


class CreditAgricoleSpider(StructuredDataSpider):
    name = "credit_agricole"
    item_attributes = {"brand": "Crédit Agricole", "brand_wikidata": "Q590952"}
    allowed_domains = ["agences.credit-agricole.fr"]
    wanted_types = ["FinancialService"]
    time_format = "%H:%M:%S"
    drop_attributes = {"image", "facebook", "twitter"}

    async def start(self):
        yield Request("https://agences.credit-agricole.fr/plan.html", self.parse_directory)

    def parse_directory(self, response: Response):
        if agencies := response.xpath("//npc-on-map-agency-selection/@agencies").get():
            for agency in json.loads(agencies):
                # Type 1 is a branch. Others are cash points in shops, estate agencies and the like.
                if agency["type"] == 1:
                    yield response.follow(agency["detailUrl"], self.parse_sd)
        else:
            yield from response.follow_all(xpath='//a[starts-with(@href, "/plan/")]', callback=self.parse_directory)

    def post_process_item(self, item, response, ld_data, **kwargs):
        item["branch"] = item.pop("name").removeprefix("Agence ")
        features = [f["name"] for f in ld_data.get("amenityFeature", [])]
        apply_yes_no(Extras.ATM, item, "Guichet automatique" in features)
        apply_yes_no(Extras.WHEELCHAIR, item, "Accès handicapé" in features)
        apply_category(Categories.BANK, item)
        yield item
