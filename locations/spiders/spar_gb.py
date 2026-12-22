from collections import deque
from typing import Any, AsyncIterator

import scrapy
from scrapy.http import JsonRequest, Response
from twisted.python.failure import Failure

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.dict_parser import DictParser
from locations.pipelines.address_clean_up import clean_address
from locations.spiders.royal_mail_gb import POST_OFFICE
from locations.spiders.spar_aspiag import SPAR_SHARED_ATTRIBUTES

API_URL = "https://www.spar.co.uk/umbraco/api/storelocationapi/stores"
MAX_SERVICE_PAGES = 50  # Safety limit to prevent infinite pagination


class SparGBSpider(scrapy.Spider):
    name = "spar_gb"
    item_attributes = SPAR_SHARED_ATTRIBUTES
    custom_settings = {"ROBOTSTXT_OBEY": False}

    # The "Services" list in each store record only ever contains Petrol Station, Post Office and Car Wash.
    # The full set of services is only exposed through the "services" filter of the same API, so the
    # filtered lists are matched to stores by id.
    SERVICE_FILTERS = {
        "ATM": Extras.ATM,
        "Cash Back": Extras.CASH_WITHDRAWAL,
        "Off Licence": "sells:alcohol",
        "Lottery": "sells:lottery",
        "Paypoint": "paypoint",
        "Payzone": "payzone",
        "Wi-Fi": Extras.WIFI,
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.stores_by_service: dict[str, set[int]] = {service: set() for service in self.SERVICE_FILTERS}
        self.service_distances = dict.fromkeys(self.SERVICE_FILTERS, -1.0)
        self.pending_stores = deque()
        self.failed_services: set[str] = set()

    async def start(self) -> AsyncIterator[JsonRequest]:
        yield JsonRequest(url=f"{API_URL}?pageNumber=1", meta={"page": 1})
        for service in self.SERVICE_FILTERS:
            yield self.service_request(service, 1)

    def service_request(self, service: str, page: int) -> JsonRequest:
        return JsonRequest(
            url=f"{API_URL}?pageNumber={page}&services={service}",
            callback=self.parse_service,
            errback=self.service_failed,
            cb_kwargs={"service": service, "page": page},
        )

    def parse_service(self, response: Response, service: str, page: int) -> Any:
        try:
            stores = response.json()["storeList"]
        except (KeyError, ValueError) as e:
            self.logger.error(f"Service lookup for {service} failed to parse response: {e!r}")
            self.crawler.stats.inc_value("atp/spar_gb/failed_service")
            self.failed_services.add(service)
            del self.service_distances[service]
            yield from self.parse_ready_stores()
            return
        self.stores_by_service[service].update(store["Id"] for store in stores)
        if len(stores) == 10 and page < MAX_SERVICE_PAGES:
            self.service_distances[service] = stores[-1]["DistanceMetres"]
            yield self.service_request(service, page + 1)
        else:
            del self.service_distances[service]
        yield from self.parse_ready_stores()

    def service_failed(self, failure: Failure) -> Any:
        service = failure.request.cb_kwargs["service"]
        self.logger.error(f"Service lookup for {service} failed, not tagging it: {failure.value!r}")
        self.crawler.stats.inc_value("atp/spar_gb/failed_service")
        self.failed_services.add(service)
        del self.service_distances[service]
        yield from self.parse_ready_stores()

    def parse(self, response: Response, **kwargs: Any) -> Any:
        try:
            stores = response.json()["storeList"]
        except (KeyError, ValueError) as e:
            self.logger.error(f"Failed to parse main store list: {e!r}")
            return
        page_no = response.meta.get("page", 1)
        if len(stores) == 10 and page_no < 500:
            yield JsonRequest(url=f"{API_URL}?pageNumber={page_no + 1}", meta={"page": page_no + 1})

        self.pending_stores.extend(stores)
        yield from self.parse_ready_stores()

    def parse_ready_stores(self) -> Any:
        # All lists are sorted by distance. Wait for every filter to pass the
        # store, including equal distances split across consecutive pages.
        limit = min(self.service_distances.values(), default=float("inf"))
        while self.pending_stores and self.pending_stores[0]["DistanceMetres"] < limit:
            store = self.pending_stores.popleft()
            item = DictParser.parse(store)
            item["website"] = "https://www.spar.co.uk" + store["StoreUrl"].rstrip("/")
            item["street_address"] = clean_address(
                [store.get("Address1"), store.get("Address2"), store.get("Address3")]
            )

            services = [s["Name"] for s in store["Services"]]

            for service, tag in self.SERVICE_FILTERS.items():
                if service in self.failed_services:
                    continue
                apply_yes_no(tag, item, store["Id"] in self.stores_by_service[service])
            apply_yes_no(Extras.CAR_WASH, item, "Car Wash" in services)
            if "Post Office" in services:
                item["extras"]["post_office"] = "post_partner"
                item["extras"]["post_office:brand"] = POST_OFFICE["brand"]
                item["extras"]["post_office:brand:wikidata"] = POST_OFFICE["brand_wikidata"]

            apply_category(Categories.SHOP_CONVENIENCE, item)

            yield item
