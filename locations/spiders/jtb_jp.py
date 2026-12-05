import re

from locations.categories import Categories, apply_category
from locations.storefinders.yext import YextSpider


class JtbJPSpider(YextSpider):
    name = "jtb_jp"
    item_attributes = {"brand": "JTB", "brand_wikidata": "Q6109053"}
    api_key = "2a6c3717789d33b00e4a0f709595340d"
    # Shops list the brand-wide Twitter and Instagram accounts
    drop_attributes = {"twitter", "contact:instagram"}

    def make_request(self, next_offset):
        # The account also holds about 10,000 FAQ, consultant and sightseeing entities
        request = super().make_request(next_offset)
        return request.replace(url=request.url + "&entityTypes=location")

    def parse_item(self, item, location, **kwargs):
        # Only JTB's own shops (j/t ids): skip partner agencies (b*), wedding desks, remote desks and test entries
        if not re.fullmatch(r"[jt]\d+-\d+", location["meta"]["id"]) or any(
            word in location["name"] for word in ("閉店", "テスト")  # closed, test
        ):
            return
        if website := item.get("website"):
            if "branch.jtbbwt.com" in website:
                return  # Corporate sales offices
            item["website"] = website.split("?")[0]
        item["branch"] = item.pop("name").removeprefix("JTB").removeprefix("ＪＴＢ").strip()
        apply_category(Categories.SHOP_TRAVEL_AGENCY, item)
        yield item
