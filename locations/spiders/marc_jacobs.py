from scrapy import Request, Spider
from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours
from locations.items import Feature
from locations.pipelines.address_clean_up import merge_address_lines
from locations.user_agents import BROWSER_DEFAULT


class MarcJacobsSpider(Spider):
    name = "marc_jacobs"
    item_attributes = {"brand": "Marc Jacobs", "brand_wikidata": "Q108190893"}
    start_urls = ["https://www.marcjacobs.com/us-en/stores/"]
    custom_settings = {"ROBOTSTXT_OBEY": False, "USER_AGENT": BROWSER_DEFAULT}

    def parse(self, response: TextResponse, **kwargs):
        for store in response.css(".store-details"):
            item = Feature()
            item["ref"] = store.attrib["data-store-id"]
            store_type = " ".join(store.css(".store-badges.title .store-badge::text").getall()).strip()
            item["email"] = store.css(".store-email a::attr(href)").get("").removeprefix("mailto:").strip() or None
            if store_type not in ("Boutique", "Outlet", "Flag Ship") and not (
                not store_type and item["email"] and item["email"].lower().endswith("@marcjacobs.com")
            ):
                continue
            item["branch"] = store.css(".store-name .name::text").get("").strip().removeprefix("Marc Jacobs ") or None
            address = store.xpath('.//div[contains(@class, "store-address")]/a/span')
            if len(address) == 2:
                street_parts = [
                    line.strip()
                    for t in address[0].xpath(".//text()").getall()
                    for line in t.splitlines()
                    if line.strip()
                ]
                if len(street_parts) > 1:
                    item["street_address"] = merge_address_lines(street_parts[:-1])
                    item["city"] = street_parts[-1]
                elif street_parts:
                    item["street_address"] = street_parts[0]
                state_parts = [
                    line.strip()
                    for t in address[1].xpath(".//text()").getall()
                    for line in t.splitlines()
                    if line.strip()
                ]
                if len(state_parts) == 2:
                    item["state"] = state_parts[0]
                    item["postcode"] = state_parts[1]
                elif len(state_parts) == 1 and len(state_parts[0]) <= 10:
                    item["postcode"] = state_parts[0]
            directions = store.css(".store-address a::attr(href)").get("")
            if "daddr=" in directions:
                item["lat"], item["lon"] = directions.split("daddr=")[1].split(",")
                if float(item["lat"]) < 0 and float(item["lon"]) < 60:
                    item["lat"], item["lon"] = item["lon"], item["lat"]
            item["phone"] = store.css(".store-phone a::attr(href)").get("").removeprefix("tel:") or None
            item["website"] = response.urljoin(store.css("a.storeDetails-btn::attr(href)").get())
            oh = OpeningHours()
            for line in store.css(".store-hours .store-content p::text").getall():
                oh.add_ranges_from_string(line)
            item["opening_hours"] = oh
            apply_category(Categories.SHOP_CLOTHES, item)
            yield item

        view_more = response.css(".viewmorebtn__data")
        if view_more and float(view_more.attrib["data-viewmorecount"]) > 0:
            start = response.meta.get("start", 0) + int(float(view_more.attrib["data-count"]))
            yield Request(
                f"https://www.marcjacobs.com/us-en/stores/?region=&countryCode=&stateCode=&viewMoreClickCount=1&startIndex={start}&enableInfiniteScroll=true&isAjax=true",
                meta={"start": start},
            )
