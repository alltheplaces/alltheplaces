import re
from itertools import takewhile
from typing import Iterable

import reverse_geocoder

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.pipelines.address_clean_up import merge_address_lines
from locations.storefinders.storepoint import StorepointSpider


class GongChaSpider(StorepointSpider):
    name = "gong_cha"
    item_attributes = {"brand": "Gong Cha", "brand_wikidata": "Q5581670"}
    key = "166d1c54519253"

    def parse_item(self, item: Feature, location: dict, **kwargs) -> Iterable[Feature]:
        if result := reverse_geocoder.get((float(item["lat"]), float(item["lon"])), mode=1, verbose=False):
            if result["cc"] == "KR":
                return  # South Korean locations are covered by the gong_cha_kr spider
        if item["addr_full"].endswith(", Canada"):
            *street, city, province, _ = item["addr_full"].split(", ")
            province, postcode = re.fullmatch(r"(\D+?)\.?(?: (\w?\d.*))?", province).groups("")
            # The street field often repeats the city, postcode and province
            item["street_address"] = merge_address_lines(takewhile(lambda part: not part.endswith(city), street))
            item["city"] = city
            item["state"] = {"On": "ON", "OT": "ON", "Qc": "QC", "QB": "QC"}.get(province, province)
            item["postcode"] = postcode.upper()
            item["country"] = "CA"
            item["addr_full"] = merge_address_lines(
                [item["street_address"], city, f"{item['state']} {item['postcode']}", "Canada"]
            )
        item["website"] = f"https://www.gong-cha.com/store-finder?l={location['id']}"
        item["branch"] = item.pop("name").removeprefix("Gong Cha ").removeprefix("Gong cha ")
        item["branch"] = re.sub(r" \(relocate(?:d)?(?: from [^)]+)?\)$", "", item["branch"], flags=re.I)
        apply_category(Categories.CAFE, item)
        yield item
