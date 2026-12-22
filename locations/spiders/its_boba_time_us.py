import re
from html import unescape

from scrapy import Spider

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours
from locations.items import Feature


class ItsBobaTimeUSSpider(Spider):
    name = "its_boba_time_us"
    item_attributes = {"brand": "It's Boba Time", "brand_wikidata": "Q119951349"}
    start_urls = ["https://itsbobatime.com/location-load.php?lat=34.0467&lng=-118.2559&status=2"]

    # Source records excluded at the maintainer's direction: 55 is a TEST
    # record with a fake phone number, 97 is the Mesa, AZ store misnamed
    # "Cannon Beach" in the source data.
    skip_refs = {"55", "97"}

    def parse(self, response, **kwargs):
        for block in response.text.split('<div class="map_list">')[1:]:
            coords = re.search(r"changeCenter\(([-\d.]+),([-\d.]+),'(\d+)'", block)
            if not coords or coords.group(3) in self.skip_refs:
                continue
            item = Feature()
            item["lat"] = coords.group(1)
            item["lon"] = coords.group(2)
            item["ref"] = coords.group(3)
            name = unescape(re.search(r'class="txt-b"[^>]*>\s*([^<]+?)\s*<', block).group(1))
            address = re.search(r'<div class="map_txt">([^<]+)', block).group(1)
            parts = [p.strip() for p in address.split(",")]
            state_postcode = re.match(r"([A-Z]{2})\s+(\d{5})", parts[-1])
            item["state"] = state_postcode.group(1)
            item["postcode"] = state_postcode.group(2)
            item["city"] = parts[-2]
            item["street_address"] = ", ".join(parts[:-2])
            if phone := re.search(r"<b>Call :</b></div>\s*<div class=\"map_txt\">([^<]+)</div>", block):
                item["phone"] = phone.group(1).strip()
            if branch := re.search(r"\(([^)]+)\)$", name):
                item["branch"] = branch.group(1)
            elif name != item["city"]:
                item["branch"] = name
            oh = OpeningHours()
            for day, hours in re.findall(
                r'width:30px;">(\w+)</span>.*?letter-spacing:1px;">\s*([^<]+?)\s*<', block, re.S
            ):
                # Holiday notes can precede or follow the times, e.g. "7:00 PM Christmas Eve!"
                if times := re.match(r"(\d+:\d\d [AP]M)\s*~\s*(\d+:\d\d [AP]M)", hours):
                    oh.add_range(day, *times.groups(), time_format="%I:%M %p")
            item["opening_hours"] = oh
            apply_category(Categories.CAFE, item)
            yield item
