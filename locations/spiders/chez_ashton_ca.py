import re
from typing import Any

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import DAYS_FR, OpeningHours, sanitise_day
from locations.items import Feature
from locations.pipelines.address_clean_up import merge_address_lines


class ChezAshtonCASpider(Spider):
    name = "chez_ashton_ca"
    item_attributes = {"brand": "Chez Ashton", "brand_wikidata": "Q2963156"}
    start_urls = ["https://ashtonrestaurants.ca/succursales"]

    def parse(self, response: Response, **kwargs: Any) -> Any:
        for location in response.xpath('//div[contains(@class, "js-restaurants-map-restaurant")]'):
            item = Feature()
            item["ref"] = location.attrib["data-key"]
            item["branch"] = location.attrib["data-name"]
            item["lat"] = location.attrib["data-lat"].replace(",", ".")
            item["lon"] = location.attrib["data-lng"].replace(",", ".")
            address_lines = [
                " ".join(line.xpath("string(.)").get().split())
                for line in location.xpath('.//div[contains(@class, "restaurant__address")]//p')
                if "Téléphone" not in line.xpath("string(.)").get()
            ]
            item["addr_full"] = merge_address_lines(address_lines)
            if match := re.search(r"[A-Z]\d[A-Z] \d[A-Z]\d", item["addr_full"]):
                item["postcode"] = match.group()
            item["street_address"] = address_lines[0].split(", ")[0] if len(address_lines) == 1 else address_lines[0]
            item["city"] = (
                item["addr_full"]
                .removeprefix(item["street_address"])
                .replace(item.get("postcode", ""), "")
                .replace("(Québec)", "")
                .replace("QC", "")
                .strip(" ,")
            )
            item["state"] = "QC"
            item["phone"] = location.xpath('.//a[starts-with(@href, "tel:")]/text()').get()

            oh = OpeningHours()
            for line in location.xpath('.//div[contains(@class, "drawer__content")]//p'):
                text = " ".join(line.xpath("string(.)").get().split())
                day_name, _, range_text = text.partition(":")
                if not (day := sanitise_day(day_name.strip(), DAYS_FR)) or " à " not in range_text:
                    continue
                open_time, close_time = range_text.split(" à ")
                oh.add_range(
                    day,
                    open_time.strip().replace("minuit", "00:00").replace("h", ":"),
                    close_time.strip().replace("minuit", "00:00").replace("h", ":"),
                    time_format="%H:%M",
                )
            if oh:
                item["opening_hours"] = oh

            apply_category(Categories.FAST_FOOD, item)
            yield item
