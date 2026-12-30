import re
from typing import Iterable

import chompjs
from scrapy.http import Response
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.hours import DAYS_FULL, OpeningHours
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider
from locations.user_agents import BROWSER_DEFAULT

# Metropolitan France + French overseas departments only. The storefinder also
# lists franchise stores in BE/CH/IT/LB that don't share the JouéClub brand
# consistently (some Italian entries carry no "JouéClub" in their name at all).
ALLOWED_COUNTRIES = {"FR", "GP", "MQ", "GF", "RE", "YT"}


class JoueclubSpider(SitemapSpider, StructuredDataSpider):
    name = "joueclub"
    item_attributes = {"brand": "JouéClub", "brand_wikidata": "Q3187152"}
    sitemap_urls = ["https://www.joueclub.fr/robots.txt"]
    sitemap_follow = ["Store"]
    wanted_types = ["ToyStore"]
    custom_settings = {"USER_AGENT": BROWSER_DEFAULT, "ROBOTSTXT_OBEY": False}

    def post_process_item(self, item: Feature, response: Response, ld_data: dict, **kwargs) -> Iterable[Feature]:

        if item.get("country") not in ALLOWED_COUNTRIES or not item.get("name"):
            return

        if (item.get("postcode") or "").startswith("980"):
            return

        apply_category(Categories.SHOP_TOYS, item)

        item["branch"] = re.sub(r"(?i)^jouéclub\s+", "", item.pop("name")).strip()
        store_data_js = response.xpath("//script[contains(text(), 'storeData')]/text()").get()
        if store_data_js:
            store = chompjs.parse_js_object(store_data_js.split("window.__change['2'] = ", 1)[1])["storeData"]

            address_fields = store["address"]["fields"]
            if address_fields.get("street_number"):
                item["housenumber"] = address_fields["street_number"]
                item["street"] = address_fields["street"]
                item.pop("street_address", None)

            item["opening_hours"] = OpeningHours()
            for day in sorted(store["hours"]["openingHours"], key=lambda d: d["viewPos"]):
                weekday = DAYS_FULL[day["viewPos"]]
                am_begin, am_end, pm_begin, pm_end = day["amBegin"], day["amEnd"], day["pmBegin"], day["pmEnd"]
                if not any((am_begin, am_end, pm_begin, pm_end)):
                    item["opening_hours"].set_closed(weekday)
                elif am_begin and pm_end and not am_end and not pm_begin:
                    item["opening_hours"].add_range(weekday, am_begin, pm_end)
                else:
                    item["opening_hours"].add_range(weekday, am_begin, am_end)
                    item["opening_hours"].add_range(weekday, pm_begin, pm_end)

        yield item
