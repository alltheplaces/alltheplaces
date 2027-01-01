from typing import AsyncIterator, Iterable

from scrapy import Request, Spider
from scrapy.http import JsonRequest, TextResponse

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours, sanitise_day
from locations.items import Feature


class MissMilliesGBSpider(Spider):
    name = "miss_millies_gb"
    item_attributes = {"brand": "Miss Millie's", "brand_wikidata": "Q117856745"}
    allowed_domains = ["missmillies.co.uk"]

    async def start(self) -> AsyncIterator[JsonRequest]:
        yield JsonRequest(url="https://missmillies.co.uk/wp-json/millies/map", callback=self.parse_map)

    def parse_map(self, response: TextResponse) -> Iterable[JsonRequest]:
        locations = {feature["properties"]["id"]: feature["geometry"] for feature in response.json()["features"]}
        yield JsonRequest(
            url="https://missmillies.co.uk/wp-json/wp/v2/mm_stores?per_page=100",
            callback=self.parse_api,
            cb_kwargs={"locations": locations},
        )

    def parse_api(self, response: TextResponse, locations: dict) -> Iterable[Request]:
        for store in response.json():
            yield Request(
                url=store["link"],
                callback=self.parse_store,
                cb_kwargs={
                    "ref": str(store["id"]),
                    "branch": store["title"]["rendered"],
                    "geometry": locations[store["id"]],
                },
            )

    def parse_store(self, response: TextResponse, ref: str, branch: str, geometry: dict) -> Iterable[Feature]:
        item = Feature()
        item["ref"] = ref
        item["branch"] = branch
        item["website"] = response.url
        item["geometry"] = geometry
        item["addr_full"] = response.xpath('//h2[text()="Address"]/following-sibling::p/text()').get()
        item["phone"] = response.css('a[href^="tel:"]::attr(href)').get()
        item["email"] = response.css('a[href^="mailto:"]::attr(href)').get()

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
