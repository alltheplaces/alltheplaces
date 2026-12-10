import math
from typing import Any, AsyncIterator, Iterable

from scrapy import Request
from scrapy.http import JsonRequest, Response
from scrapy_camoufox.page import PageMethod

from locations.camoufox_spider import CamoufoxSpider
from locations.categories import Categories, apply_category, apply_yes_no
from locations.dict_parser import DictParser
from locations.hours import DAYS, OpeningHours
from locations.items import Feature
from locations.settings import DEFAULT_CAMOUFOX_SETTINGS

ALLOWED_RESOURCE_TYPES = ["document", "script", "fetch", "xhr"]

# The API silently falls back to a page size of 25 for any limit above 100.
PAGE_SIZE = 100

API_URL = (
    "/api-site/website/office/?locale=ru"
    "&coords[startLat]=-90&coords[startLong]=-180&coords[endLat]=90&coords[endLong]=180"
    "&limit=%d&page=" % PAGE_SIZE
)

# Poll the API until it answers HTTP 200, which means the anti-bot challenge has been
# solved and the page has reloaded. A fetch made before that gets an HTTP 418.
# The successful response is kept in window.__offices, so the page is requested only
# once: a second identical request right after the first one can get blocked.
FETCH_PAGE_JS = """async (page) => {
    try {
        const response = await fetch("%s" + page, {headers: {"Accept": "application/json"}});
        if (!response.ok) return false;
        window.__offices = (await response.json()).data;
        return true;
    } catch (e) {
        return false; // page is mid-reload
    }
}""" % API_URL

READ_RESULT_JS = "() => window.__offices"


class SdekSpider(CamoufoxSpider):
    name = "sdek"
    allowed_domains = ["www.cdek.ru"]
    item_attributes = {"brand": "СДЭК", "brand_wikidata": "Q28665980"}
    custom_settings = DEFAULT_CAMOUFOX_SETTINGS | {
        "CAMOUFOX_ABORT_REQUEST": lambda request: request.resource_type not in ALLOWED_RESOURCE_TYPES,
        "DOWNLOAD_DELAY": 2,
        "CONCURRENT_REQUESTS": 1,
    }

    def page_request(self, page: int) -> JsonRequest:
        return JsonRequest(
            url="https://www.cdek.ru/ru/offices/",
            meta={
                "page": page,
                # The navigation itself can return 418 while the challenge runs.
                "handle_httpstatus_list": [418],
                "camoufox_page_methods": [
                    PageMethod("wait_for_function", FETCH_PAGE_JS, arg=page, polling=3000, timeout=90000),
                    PageMethod("evaluate", READ_RESULT_JS),
                ],
            },
            dont_filter=True,
        )

    async def start(self) -> AsyncIterator[JsonRequest]:
        yield self.page_request(1)

    def parse(self, response: Response, **kwargs: Any) -> Iterable[Feature | Request]:
        # Index 1 is the read, index 0 is the fetch.
        result = response.meta["camoufox_page_methods"][1].result

        if response.meta["page"] == 1:
            for page in range(2, math.ceil(result["amount"] / PAGE_SIZE) + 1):
                yield self.page_request(page)

        for poi in result["data"]:
            item = DictParser.parse(poi)
            item["street_address"] = item.pop("addr_full", None)
            item["ref"] = poi.get("code")
            item["website"] = f'https://www.cdek.ru/ru/offices/view/{item["ref"]}/'
            item["lat"] = poi.get("geoLatitude")
            item["lon"] = poi.get("geoLongitude")

            category = poi.get("type")
            if category == "PVZ":
                apply_category(Categories.POST_OFFICE, item)
            elif category == "POSTAMAT":
                apply_category(Categories.PARCEL_LOCKER, item)
                apply_yes_no("parcel_mail_in", item, poi.get("isReception"))
                apply_yes_no("parcel_pickup", item, poi.get("isHangout"))
            self.parse_hours(item, poi)
            item["extras"]["brand:en"] = "SDEK"
            yield item

    def parse_hours(self, item: Feature, poi: dict) -> None:
        if hours := poi.get("worktimes"):
            try:
                oh = OpeningHours()
                for hour in hours:
                    oh.add_range(
                        day=DAYS[hour["day"] - 1],
                        open_time=hour["startTime"],
                        close_time=hour["stopTime"],
                        time_format="%H:%M:%S",
                    )
                item["opening_hours"] = oh
            except Exception as e:
                self.logger.warning(f"Failed to parse hours: {hours}, {e}")
