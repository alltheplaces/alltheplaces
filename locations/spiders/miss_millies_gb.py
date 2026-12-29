import re
from typing import Any, AsyncIterator, Iterable

from scrapy import Request, Spider
from scrapy.http import JsonRequest, Response, TextResponse

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours, sanitise_day
from locations.items import Feature


class MissMilliesGBSpider(Spider):
    name = "miss_millies_gb"
    item_attributes = {"brand": "Miss Millie's", "brand_wikidata": "Q117856745"}
    allowed_domains = ["missmillies.co.uk"]

    async def start(self) -> AsyncIterator[JsonRequest]:
        yield JsonRequest(url="https://missmillies.co.uk/wp-json/wp/v2/mm_stores?per_page=100", callback=self.parse_api)

    def parse_api(self, response: Response, **kwargs: Any) -> Iterable[Request]:
        for store in response.json():
            yield Request(
                url=store["link"],
                callback=self.parse_store,
                cb_kwargs={"ref": str(store["id"]), "branch": store["title"]["rendered"]},
            )

    def parse_store(self, response: TextResponse, ref: str, branch: str) -> Iterable[Feature]:
        item = Feature()
        item["ref"] = ref
        item["branch"] = branch
        item["website"] = response.url
        item["addr_full"] = response.xpath('//h2[text()="Address"]/following-sibling::p/text()').get()
        item["phone"] = response.css('a[href^="tel:"]::attr(href)').get()
        item["email"] = response.css('a[href^="mailto:"]::attr(href)').get()

        directions = response.css("a.directions-link::attr(href)").get("")
        if match := re.search(r"!3d(-?[\d.]+)!4d(-?[\d.]+)", directions):
            item["lat"], item["lon"] = match.groups()
        elif match := re.search(r"maps/dir//(-?[\d.]+),(-?[\d.]+)", directions):
            item["lat"], item["lon"] = match.groups()

        hours = OpeningHours()
        for row in response.css("div.hours_wrapper table tr"):
            day = sanitise_day(row.css("th::text").get(""))
            if day is None:
                continue
            times = row.css("td::text").get("").strip()
            if times == "Closed":
                hours.set_closed(day)
            else:
                open_time, close_time = times.split(" - ")
                hours.add_range(day, open_time, close_time, time_format="%I:%M %p")
        item["opening_hours"] = hours

        apply_category(Categories.FAST_FOOD, item)
        yield item
