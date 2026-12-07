import re
from html import unescape
from urllib.parse import parse_qs, urlparse

import chompjs
from scrapy import Selector, Spider

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours
from locations.items import Feature
from locations.pipelines.address_clean_up import merge_address_lines

STREET_RE = re.compile(
    r"^(.*?(?:Ave\.?|Blvd\.?|St\.?|Dr\.?|Rd\.?|Parkway|Pkwy|Way|Ct\.?|Ln\.?|Plaza|Pike|Street|Road|"
    r"Highway|Ctr\.?|Circle|Drive|Avenue|Boulevard)(?:\s+[NSEW]\.?)?"
    r"(?:,?\s+(?:Suite|Ste\.?|Unit)\s*#?\s*[\w-]+|,?\s+#[\w-]+|,?\s+&\s*\d+){0,2}),?\s+(.+)$"
)
STATE_RE = re.compile(r"^(.*?),?\s+([A-Z]{2})\s+(\d{5})$")


class CaliforniaFishGrillUSSpider(Spider):
    name = "california_fish_grill_us"
    item_attributes = {"brand": "California Fish Grill", "brand_wikidata": "Q55606435"}
    start_urls = ["https://www.cafishgrill.com/pages/locations"]

    def parse(self, response, **kwargs):
        script = "".join(response.xpath('//script/text()[contains(., "storesObj.stores.push")]').getall())
        for m in re.findall(r"storesObj\.stores\.push\((\{.*?\})\);", script, re.S):
            location = chompjs.parse_js_object(m)
            item = Feature()
            restaurant_id = parse_qs(urlparse(location["url"]).query).get("restaurantId")
            item["ref"] = restaurant_id[0] if restaurant_id else location["Fcilty_nam"]
            item["branch"] = location["Fcilty_nam"]
            item["lat"] = location["Ycoord"]
            item["lon"] = location["Xcoord"]
            item["phone"] = location["Phone_number"].removeprefix("Phone:")
            item["image"] = response.urljoin(location["Image"])

            lines = [line.strip() for line in re.split(r"[\n|]", unescape(location["Locality"])) if line.strip()]
            item["addr_full"] = merge_address_lines(lines)
            if len(lines) > 1:
                city_state = STATE_RE.match(lines[-1])
                item["street_address"] = merge_address_lines(lines[:-1])
                item["city"] = city_state.group(1)
                item["state"] = city_state.group(2)
                item["postcode"] = city_state.group(3)
            else:
                state_match = STATE_RE.match(lines[0])
                item["state"] = state_match.group(2)
                item["postcode"] = state_match.group(3)
                street_match = STREET_RE.match(state_match.group(1))
                if street_match:
                    item["street_address"] = street_match.group(1)
                    item["city"] = street_match.group(2)

            hours_text = " ".join(Selector(text=location["Street_add"]).xpath("//text()").getall())
            item["opening_hours"] = OpeningHours()
            item["opening_hours"].add_ranges_from_string(" ".join(hours_text.split()))

            apply_category(Categories.FAST_FOOD, item)
            item["extras"]["cuisine"] = "seafood"
            yield item
