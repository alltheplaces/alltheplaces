import re

from locations.json_blob_spider import JSONBlobSpider
from locations.pipelines.address_clean_up import merge_address_lines


class GAndWNLSpider(JSONBlobSpider):
    name = "g_and_w_nl"
    item_attributes = {"brand": "G&W GezondheidsWinkel", "brand_wikidata": "Q122903937"}
    start_urls = ["https://www.gezondheidswinkel.nl/api/companies?Culture=nl-NL&Source=webshop&MaxResults=0"]
    locations_key = "Stores"
    needs_json_request = True

    def post_process_item(self, item, response, location):
        item["name"] = location["Title"]
        # "Faunastraat 86 /1531WH / Wormer"; a slash without spaces is a house number ("1/3")
        item["addr_full"] = merge_address_lines(re.split(r"\s/|/\s", location["PlainSummary"]))
        item["website"] = "https://www.gezondheidswinkel.nl/vestigingen/" + location["Url"]
        yield item
