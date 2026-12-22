from collections.abc import AsyncIterator, Iterable
from typing import Any

from scrapy import Spider
from scrapy.http import Request, Response

from locations.items import Feature

# https://location-cloud.navitime.co.jp/


class LocationCloudSpider(Spider):
    dataset_attributes: dict = {"source": "api"}

    api_endpoint: str
    additional_args: str = ""
    website_formatter: str = ""

    async def start(self) -> AsyncIterator[Request]:
        yield self._get_page(0)

    def _get_page(self, offset: int):
        return Request(
            f"{self.api_endpoint}?datum=wgs84&limit=500{self.additional_args}&offset={offset}",
            meta={"offset": offset},
        )

    def parse(self, response: Response, **kwargs: Any) -> Any:
        data = response.json()  # ty: ignore[missing-attribute]

        for location in data["items"]:
            if not self.include_location(location):
                continue
            item = Feature()
            if self.website_formatter:
                item["website"] = self.website_formatter.format(location["code"])
            item["ref"] = location["code"]
            item["lat"] = location["coord"]["lat"]
            item["lon"] = location["coord"]["lon"]
            item["addr_full"] = location.get("address_name")
            item["postcode"] = location.get("postal_code")

            if self._has_parse_detail_page_override():
                yield Request(
                    item["website"],
                    callback=self._parse_detail_page,
                    cb_kwargs={"item": item, "source_feature": location},
                )
            else:
                yield from self.post_process_feature(item, location)

        if data["count"]["offset"] + data["count"]["limit"] < data["count"]["total"]:
            yield self._get_page(data["count"]["limit"] + response.meta["offset"])

    def _has_parse_detail_page_override(self) -> bool:
        return type(self).parse_detail_page is not LocationCloudSpider.parse_detail_page

    def _parse_detail_page(self, response: Response, item: Feature, source_feature: dict) -> Iterable[Feature]:
        for parsed in self.parse_detail_page(response, item, source_feature):
            yield from self.post_process_feature(parsed, source_feature)

    def include_location(self, location: dict) -> bool:
        """Override to skip a location before its detail page is requested."""
        return True

    def post_process_feature(self, item: Feature, source_feature: dict, **kwargs) -> Iterable[Feature]:
        """Override with any pre-processing on the item."""
        yield item

    def parse_detail_page(self, response: Response, item: Feature, source_feature: dict) -> Iterable[Feature]:
        """Override with any pre-processing on the item."""
        yield item
