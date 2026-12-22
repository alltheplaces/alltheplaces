import re
from typing import Iterable

from scrapy import FormRequest, Spider
from scrapy.http import Response
from scrapy.selector import Selector

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours
from locations.items import Feature


class CountryKitchenUSSpider(Spider):
    name = "country_kitchen_us"
    item_attributes = {"brand": "Country Kitchen", "brand_wikidata": "Q121434650"}
    start_urls = ["https://countrykitchenrestaurants.com/locations/"]

    def parse(self, response: Response, **kwargs) -> Iterable[FormRequest]:
        yield FormRequest(
            url="https://countrykitchenrestaurants.com/wp-admin/admin-ajax.php",
            formdata={
                "action": "wpgmapembed_p_get_markers_by_map_id",
                "_wgm_p_nonce": re.search(r'"marker_render":"([^"]+)"', response.text).group(1),
                "data[map_id]": re.search(r"wgm-map-id-(\d+)", response.text).group(1),
            },
            callback=self.parse_markers,
        )

    def parse_markers(self, response: Response, **kwargs) -> Iterable:
        for marker in response.json()["markers"]:
            item = Feature()
            item["ref"] = marker["id"]
            item["lat"], item["lon"] = marker["lat_lng"].split(",")
            item["street_address"], item["city"], state_postcode = marker["address"].split(", ")
            item["state"], item["postcode"] = state_postcode.rsplit(" ", 1)
            desc = Selector(text=marker["marker_desc"])
            item["phone"] = desc.css('a[href*="tel"]::attr(href)').get().removeprefix("tel:").removeprefix("tel")
            item["website"] = response.urljoin(desc.css(".info-window-deets a::attr(href)").get())
            if marker["category_id"] == "1":
                item["name"] = "Café by Country Kitchen"
            apply_category(Categories.RESTAURANT, item)
            yield response.follow(item["website"], callback=self.parse_hours, cb_kwargs={"item": item})

    def parse_hours(self, response: Response, item: Feature, **kwargs) -> Iterable[Feature]:
        oh = OpeningHours()
        for line in response.xpath(
            '//div[contains(@class, "location-hours")]//text() | //h4[text()="HOURS"]/following-sibling::p[1]/text()'
        ).getall():
            oh.add_ranges_from_string(line)
        item["opening_hours"] = oh
        yield item
