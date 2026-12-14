import json
import re
from typing import Any

from scrapy import Request, Spider
from scrapy.http import Response
from scrapy.selector import Selector

from locations.categories import Categories, apply_category
from locations.items import Feature


class LeRepaireDeBacchusFRSpider(Spider):
    name = "le_repaire_de_bacchus_fr"
    item_attributes = {"brand": "Le Repaire de Bacchus", "brand_wikidata": "Q142545624"}
    start_urls = ["https://lerepairedebacchus.com/nos-caves/"]

    def parse(self, response: Response, **kwargs: Any) -> Any:
        nonce = re.search(r'"restNonce":"([a-f0-9]+)"', response.text).group(1)
        coords = {}
        for markers in response.xpath("//@data-markers").getall():
            for marker in json.loads(markers):
                coords[str(marker["id"])] = marker["latLang"]
        yield Request(
            "https://lerepairedebacchus.com/wp-json/wp/v2/nos-caves?per_page=100",
            callback=self.parse_list,
            cb_kwargs={"nonce": nonce, "coords": coords},
        )

    def parse_list(self, response: Response, nonce: str, coords: dict, **kwargs: Any) -> Any:
        for post in response.json():
            yield Request(
                "https://lerepairedebacchus.com/wp-json/jet-engine/v2/get-map-marker-info/"
                f"?listing_id=3890&post_id={post['id']}&source=posts",
                headers={"X-WP-Nonce": nonce},
                callback=self.parse_marker,
                cb_kwargs={"post": post, "point": coords.get(str(post["id"]))},
            )

    def parse_marker(self, response: Response, post: dict, point: dict, **kwargs: Any) -> Any:
        item = Feature()
        item["ref"] = str(post["id"])
        item["website"] = post["link"]
        item["branch"] = re.sub(r"\s+", " ", post["title"]["rendered"]).removeprefix("Le Repaire de Bacchus").strip()
        if point:
            item["lat"], item["lon"] = point["lat"], point["lng"]
        popup = Selector(text=response.json()["html"])
        fields = [t.strip() for t in popup.css(".jet-listing-dynamic-field__content::text").getall() if t.strip()]
        item["street_address"] = fields[1]
        item["postcode"] = fields[2]
        item["city"] = fields[3]
        item["phone"] = popup.xpath('//a[starts-with(@href, "tel:")]/@href').get()
        item["email"] = popup.xpath('//a[starts-with(@href, "mailto:")]/@href').get()
        apply_category(Categories.SHOP_ALCOHOL, item)
        yield item
