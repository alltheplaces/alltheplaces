from typing import AsyncIterator, Iterable
from urllib.parse import urljoin

from scrapy import Request
from scrapy.http import JsonRequest, Response
from twisted.python.failure import Failure

from locations.categories import Categories, apply_category
from locations.hours import DAYS_DE, OpeningHours
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider
from locations.linked_data_parser import LinkedDataParser


class IntersportDESpider(JSONBlobSpider):
    name = "intersport_de"
    item_attributes = {"brand": "Intersport", "brand_wikidata": "Q666888"}
    allowed_domains = ["algolianet.com", "www.intersport.de"]
    locations_key = ["results", 0, "hits"]

    async def start(self) -> AsyncIterator[JsonRequest]:
        yield JsonRequest(
            url="https://wo0kh6ox4o-1.algolianet.com/1/indexes/*/queries?x-algolia-api-key=e6103ebef9d7cbd0698bef1556ae8534&x-algolia-application-id=WO0KH6OX4O",
            data={"requests": [{"indexName": "production_intersport_stores", "hitsPerPage": 1000}]},
        )

    def pre_process_data(self, feature: dict) -> None:
        feature.update(feature.pop("_geoloc", {}))

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Request]:
        if "Intersport" not in item["name"].title():  # Not a branded location
            return
        item["branch"] = item.pop("name").title().removeprefix("Intersport ")
        item["website"] = urljoin("https://www.intersport.de/", feature["path"])
        apply_category(Categories.SHOP_SPORTS, item)
        # Some stores share a page; a few pages redirect to the retailer's own site
        yield Request(
            item["website"],
            callback=self.parse_store,
            errback=self.store_failed,
            cb_kwargs={"item": item},
            meta={"dont_redirect": True},
            dont_filter=True,
        )

    def parse_store(self, response: Response, item: Feature) -> Iterable[Feature]:
        hours = response.xpath('//div[contains(@class, "hoursTable")]')
        if not hours.xpath("./span") and "geschlossen" in hours.xpath("string()").get(""):
            return  # Closed for good: the hours table only holds a closure notice
        item["phone"] = LinkedDataParser.find_linked_data(response, "Store").get("telephone")
        item["opening_hours"] = OpeningHours()
        # Only the day/time cells: some tables add a holiday note paragraph that breaks parsing
        item["opening_hours"].add_ranges_from_string(" ".join(hours.xpath("./span/text()").getall()), DAYS_DE)
        item["email"] = response.xpath('//address//a[starts-with(@href, "mailto:")]/@href').get()
        yield item

    def store_failed(self, failure: Failure) -> Iterable[Feature]:
        item = failure.request.cb_kwargs["item"]
        # Download errors have no response for TrackSourcesMiddleware to read
        item["extras"]["@source_uri"] = failure.request.url
        yield item
