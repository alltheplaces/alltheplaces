import re
from typing import Any

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.items import Feature

STATES = ["Andhra Pradesh", "Bihar", "Madhya Pradesh", "Telangana"]


class PistaHouseINSpider(Spider):
    name = "pista_house_in"
    item_attributes = {"brand": "Pista House", "brand_wikidata": "Q123377238"}
    start_urls = ["https://pistahouse.in/pages/store-locator-1"]

    def parse(self, response: Response, **kwargs: Any) -> Any:
        panels = {}
        for panel in response.css("div.js-tab-panel"):
            handle = panel.attrib["id"].removeprefix("store-selector-tab-")
            text = " ".join(" ".join(panel.css(".rte *::text").getall()).split())
            panels[handle] = text

        for marker in response.css("li[data-latitude]"):
            if not marker.attrib.get("data-name"):
                continue
            item = Feature()
            item["ref"] = marker.attrib["data-id"]
            item["branch"] = marker.attrib["data-name"]
            item["lat"] = marker.attrib["data-latitude"]
            item["lon"] = marker.attrib["data-longitude"]
            item["country"] = "IN"

            address = panels.get(item["ref"], "")
            if match := re.search(r"\b(?:Address|Adress)\s*:\s*", address):
                if not any(char.isdigit() for char in address[: match.start()]):
                    address = address[match.end() :]
            address = re.split(r",?\s*Mobile( Number)?\s*[:\-]?\s*\d{10}", address)[0]
            if address.lower().startswith("pista house"):
                first, _, rest = address.partition(",")
                if any(char.isdigit() for char in first):
                    address = re.sub(r"^pista house\s*-?\s*", "", address, flags=re.IGNORECASE)
                    first, _, rest = address.partition(",")
                    if item["branch"].lower() in first.lower():
                        cut = first.lower().find(item["branch"].lower()) + len(item["branch"])
                        tail = first[cut:].strip(" :-")
                        address = tail + (f",{rest}" if rest else "") if tail else rest
                    else:
                        address = re.sub(rf"^{re.escape(item['branch'])}\s*:?\s*", "", address, flags=re.IGNORECASE)
                else:
                    address = rest
            if match := re.search(rf",\s*({'|'.join(STATES)})\s+(\d{{6}})", address):
                item["state"] = match.group(1)
                item["postcode"] = match.group(2)
                before = [part.strip() for part in address[: match.start()].split(",") if part.strip()]
                if before:
                    item["city"] = before[-1]
            item["addr_full"] = address.strip(" ,.")
            item["branch"] = re.sub(r"^pista house\s*[-|]?\s*", "", item["branch"], flags=re.IGNORECASE)

            apply_category(Categories.SHOP_BAKERY, item)
            yield item
