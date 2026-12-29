from typing import Any, AsyncIterator

from scrapy.http import JsonRequest, Response

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider
from locations.pipelines.address_clean_up import merge_address_lines

API = "https://maps.churchofjesuschrist.org/api/maps-proxy/v2/locations"


class ChurchOfJesusChristLatterDaySaintsSpider(JSONBlobSpider):
    name = "church_of_jesus_christ_latter_day_saints"
    item_attributes = {
        "name": "The Church of Jesus Christ of Latter-day Saints",
        "operator": "The Church of Jesus Christ of Latter-day Saints",
        "operator_wikidata": "Q42504",
    }
    custom_settings = {"DEFAULT_REQUEST_HEADERS": {"Referer": "https://maps.churchofjesuschrist.org/"}}

    async def start(self) -> AsyncIterator[JsonRequest]:
        yield JsonRequest(
            f"{API}/clusters?extent=-180,-90,180,90&zoom=22&layers=MEETINGHOUSE", callback=self.parse_clusters
        )

    def parse_clusters(self, response: Response, **kwargs: Any) -> Any:
        ids = [
            location.removeprefix("MEETINGHOUSE:") for cluster in response.json() for location in cluster["locations"]
        ]
        for i in range(0, len(ids), 100):
            yield JsonRequest(f"{API}?ids={','.join(ids[i : i + 100])}")

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Any:
        item["branch"] = feature["name"]
        item["name"] = None
        if address := feature.get("address"):
            item["street_address"] = merge_address_lines([address.get("street1"), address.get("street2")])
        item["lon"], item["lat"] = feature["coordinates"]
        if website := item.get("website"):
            item["website"] = website.split("?")[0]
        if hours := feature.get("hours"):
            item["extras"]["service_times"] = hours["code"]
        apply_category(Categories.PLACE_OF_WORSHIP, item)
        item["extras"]["religion"] = "christian"
        item["extras"]["denomination"] = "mormon"
        yield item
