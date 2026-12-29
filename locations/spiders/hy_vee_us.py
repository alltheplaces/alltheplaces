import json
from typing import Any

from scrapy.http import Response
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours
from locations.items import Feature


class HyVeeUSSpider(SitemapSpider):
    name = "hy_vee_us"
    item_attributes = {"brand": "Hy-Vee", "brand_wikidata": "Q1639719"}
    allowed_domains = ["www.hy-vee.com"]
    sitemap_urls = ["https://www.hy-vee.com/sitemap-locations.xml"]
    sitemap_rules = [(r"/stores/\d+$", "parse")]

    def parse(self, response: Response, **kwargs: Any) -> Any:
        data = json.loads(response.xpath('//script[@id="__NEXT_DATA__"]/text()').get())
        store_details = data["props"]["pageProps"]["storeDetails"]
        location = store_details["page"]["rows"][0]["components"][0]["data"]
        schema = store_details["seo"]["pageSchema"]

        item = Feature()
        item["ref"] = data["props"]["pageProps"]["storeCode"]
        item["lat"] = location["latitude"]
        item["lon"] = location["longitude"]
        item["street_address"] = schema["address"]["streetAddress"]
        item["city"] = schema["address"]["addressLocality"]
        item["state"] = schema["address"]["addressRegion"]
        item["postcode"] = schema["address"]["postalCode"]
        item["phone"] = location["phoneNumber"]
        item["website"] = response.url
        item["image"] = (location.get("image") or {}).get("url")
        if place_id := location.get("googlePlaceId"):
            item["extras"]["ref:google:place_id"] = place_id

        name = location["name"]
        if " Drugstore" in name:
            item["branch"] = name.replace(" Drugstore", "")
            apply_category(Categories.PHARMACY, item)
        elif name.endswith(" Pharmacy Clinic"):
            item["branch"] = name.removesuffix(" Pharmacy Clinic")
            apply_category(Categories.PHARMACY, item)
        elif name.endswith(" Fast & Fresh"):
            item["branch"] = name.removesuffix(" Fast & Fresh")
            item["name"] = "Fast & Fresh Hy-Vee"
            apply_category(Categories.SHOP_SUPERMARKET, item)
        elif name.endswith(" HealthMarket Rx"):
            item["branch"] = name.removesuffix(" HealthMarket Rx")
            item["name"] = "Hy-Vee HealthMarket Rx"
            apply_category(Categories.SHOP_SUPERMARKET, item)
        elif name.endswith(" Dollar Fresh Market"):
            item["branch"] = name.removesuffix(" Dollar Fresh Market")
            item["name"] = "Dollar Fresh Hy-Vee"
            apply_category(Categories.SHOP_SUPERMARKET, item)
        else:
            item["branch"] = name
            apply_category(Categories.SHOP_SUPERMARKET, item)

        try:
            item["opening_hours"] = oh = OpeningHours()
            for rule in schema.get("openingHoursSpecification", []):
                # Holiday exceptions have validFrom/validThrough instead of dayOfWeek
                for day in rule.get("dayOfWeek", []):
                    if rule["opens"] == rule["closes"] == "00:00":
                        oh.set_closed(day)
                    else:
                        oh.add_range(day, rule["opens"], rule["closes"])
        except Exception as e:
            self.logger.warning("Failed to parse opening hours for %s: %s", response.url, e)
            item["opening_hours"] = None

        yield item
