import json
import re

from scrapy import Selector

from locations.categories import Categories, apply_category
from locations.hours import DAYS_FR, DAYS_NL, OpeningHours
from locations.json_blob_spider import JSONBlobSpider


class WibraSpider(JSONBlobSpider):
    name = "wibra"
    item_attributes = {"brand": "Wibra", "brand_wikidata": "Q943405", "name": "Wibra"}
    start_urls = [
        "https://www.wibra.be/nl/zoek-winkel/",
        "https://www.wibra.fr/recherche-filiales/",
        "https://www.wibra.nl/zoek-winkel/",
    ]
    name_is_branch = True
    requires_proxy = True

    def extract_json(self, response):
        return json.JSONDecoder().raw_decode(response.text, response.text.index("var shops = ") + 12)[0]

    def post_process_item(self, item, response, feature):
        info = Selector(text=feature["infoWindow"])
        address = [t.strip() for t in info.xpath("//address//text()").getall() if t.strip()]
        item["branch"] = item["branch"].removeprefix("Wibra ")
        if not address:
            return
        if address[-1].startswith("Telefoon"):
            item["phone"] = address.pop().removeprefix("Telefoon:")
        item["addr_full"] = ", ".join(address)
        if re.search(r"\b\d{4} ?([A-Z]{2}|[a-z]{2})\b", item["addr_full"]):
            item["country"] = "NL"
        elif re.search(r"\b\d{5}\b", item["addr_full"]):
            item["country"] = "FR"
        else:
            item["country"] = "BE"
        # The sites also list stores abroad, but each is only accurate for its own country
        if f"wibra.{item['country'].lower()}/" not in response.url:
            return
        item["opening_hours"] = OpeningHours()
        item["opening_hours"].add_ranges_from_string(
            " ".join(info.xpath('//div[@class="openingstijden"]//span/text()').getall()),
            days=DAYS_FR if item["country"] == "FR" else DAYS_NL,
        )

        apply_category(Categories.SHOP_CLOTHES, item)

        yield item
