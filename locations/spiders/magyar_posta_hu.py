import re
from typing import Iterator

from scrapy import Spider
from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.items import Feature

MAGYAR_POSTA = {"operator": "Magyar Posta", "operator_wikidata": "Q145614"}
POST_PARTNER = {
    "post_office": "post_partner",
    "post_office:brand": "Magyar Posta",
    "post_office:brand:wikidata": "Q145614",
}


class MagyarPostaHUSpider(Spider):
    name = "magyar_posta_hu"
    allowed_domains = ["net.posta.hu"]
    start_urls = [
        "https://net.posta.hu/postoffice/public/postoffice-api/rest/postoffice/list"
        f"?searchText={digit}&types=posta,postamachine,postapoint&timestamp=0"
        for digit in "0123456789"
    ]

    def parse(self, response: TextResponse) -> Iterator[Feature]:
        data = response.json()
        if data["count"] != len(data["items"]):
            raise ValueError(f"Incomplete response from {response.url}")

        for post in data["items"]:
            item = DictParser.parse(post)
            item["street_address"] = item.pop("addr_full")

            if post["type"] == "postamachine":
                item.update({"brand": "MPL", "brand_wikidata": "Q131431491"} | MAGYAR_POSTA)
                apply_category(Categories.PARCEL_LOCKER, item)
            elif post["type"] == "postapoint":
                item["name"] = re.sub(r"^\d+ sz\. ", "", post["name"])
                item["extras"].update(POST_PARTNER)
                apply_category(Categories.GENERIC_POI, item)
            elif post["type"] == "posta":
                if post["name"].lower().endswith("postapartner"):
                    item["extras"].update(POST_PARTNER)
                else:
                    item.update(MAGYAR_POSTA)
                apply_category(Categories.POST_OFFICE, item)
            else:
                raise ValueError(f"Unknown service point type: {post['type']}")

            yield item
