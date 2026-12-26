import re
from typing import AsyncIterator, Iterable

from scrapy.http import JsonRequest, TextResponse

from locations.categories import Categories, apply_category
from locations.geo import country_iseadgg_centroids
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider

US_STATES = "AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY DC".split()
CA_PROVINCES = {"AB", "BC", "MB", "NB", "NL", "NS", "NT", "NU", "ON", "PE", "QC", "SK", "YT"}


class HotworxSpider(JSONBlobSpider):
    name = "hotworx"
    item_attributes = {"brand": "Hotworx", "brand_wikidata": "Q115527690"}
    locations_key = "studios"

    async def start(self) -> AsyncIterator[JsonRequest]:
        for state in US_STATES:
            yield JsonRequest(url=f"https://www.hotworx.net/studio-api/api/nearest-studios?state={state}&limit=all")
        for lat, lon in country_iseadgg_centroids(["CA", "IE", "AE"], 458):
            yield JsonRequest(
                url=f"https://www.hotworx.net/studio-api/api/nearest-studios?lat={lat}&lng={lon}&radius=500&limit=all"
            )

    def post_process_item(self, item: Feature, response: TextResponse, location: dict, **kwargs) -> Iterable[Feature]:
        if location["status"] != "Open Location":
            return
        item["ref"] = location["studioCode"]
        if branch := re.search(r"\(([^)]+)\)", item.pop("name")):
            item["branch"] = branch.group(1)
        item["website"] = "https://www.hotworx.net" + location["detailsUrl"]
        prefix = re.match(r"[A-Za-z]+", location["studioCode"]).group(0).upper()
        if prefix in CA_PROVINCES:
            item["country"] = "CA"
        elif prefix == "IE":
            item["country"] = "IE"
        elif prefix == "UAE":
            item["country"] = "AE"
        else:
            item["country"] = "US"
        apply_category(Categories.GYM, item)
        yield item
