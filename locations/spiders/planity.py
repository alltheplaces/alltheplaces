from typing import Any, AsyncIterator, Iterable

from scrapy.http import JsonRequest, Response

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.hours import DAYS, OpeningHours
from locations.items import Feature
from locations.storefinders.algolia import AlgoliaSpider


class PlanitySpider(AlgoliaSpider):
    name = "planity"
    api_key = "f1127013d9c640acb3006cb283d763f1"
    app_id = "DAY79MUBW3"
    index_name = "businesses"
    # plStatus 4 = "EN_LIGNE": publicly listed and bookable businesses only
    # (plStatus 1 = prospects and 2 = pending are excluded; this matches the
    # ~60k salons Planity advertises for France).
    myfilter = "plStatus = 4 AND NOT isTestBusiness:true"
    # Search-only key caps any query at 1000 hits and blocks page>0/offset, so the index is enumerated via recursive disjoint lat/lng box splits (disjoint boxes => no duplicate refs).
    max_hits = 1000

    type_categories = {
        "hair_care": Categories.SHOP_HAIRDRESSER,
        "barber_shop": Categories.SHOP_BARBER,
        "beauty_salon": Categories.SHOP_BEAUTY,
        "nails": Categories.SHOP_BEAUTY_NAILS,
        "spa": Categories.SHOP_BEAUTY_SPA,
        "tatoo": Categories.SHOP_TATTOO,
        "massotherapeute": Categories.SHOP_MASSAGE,
        "fitness": Categories.GYM,
    }

    async def start(self) -> AsyncIterator[JsonRequest]:
        yield self.box_request((-90, -180, 90, 180))

    def box_request(self, box: tuple[float, float, float, float]) -> JsonRequest:
        lat_min, lng_min, lat_max, lng_max = box
        filters = (
            f"{self.myfilter} AND location.lat >= {lat_min} AND location.lat < {lat_max}"
            f" AND location.lng >= {lng_min} AND location.lng < {lng_max}"
        )
        return JsonRequest(
            url=f"https://{self.app_id}-dsn.algolia.net/1/indexes/*/queries",
            headers={"x-algolia-api-key": self.api_key, "x-algolia-application-id": self.app_id},
            data={
                "requests": [{"indexName": self.index_name, "params": f"hitsPerPage={self.max_hits}&filters={filters}"}]
            },
            meta={"box": box},
        )

    def parse(self, response: Response, **kwargs: Any) -> Iterable[Feature | JsonRequest]:
        result = response.json()["results"][0]
        hits = result["hits"]
        lat_min, lng_min, lat_max, lng_max = response.meta["box"]
        if len(hits) < self.max_hits or lat_max - lat_min < 0.01 or lng_max - lng_min < 0.01:
            for feature in hits:
                if feature.get("objectID") and feature.get("name"):
                    self.pre_process_data(feature)
                    item = DictParser.parse(feature)
                    yield from self.post_process_item(item, response, feature) or []
        else:
            lat_mid = (lat_min + lat_max) / 2
            lng_mid = (lng_min + lng_max) / 2
            for box in (
                (lat_min, lng_min, lat_mid, lng_mid),
                (lat_min, lng_mid, lat_mid, lng_max),
                (lat_mid, lng_min, lat_max, lng_mid),
                (lat_mid, lng_mid, lat_max, lng_max),
            ):
                yield self.box_request(box)

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        item["ref"] = feature["objectID"]
        address = feature.get("address") or {}
        if address.get("street"):
            item["street_address"] = address["street"]
        if address.get("locality"):
            item["city"] = address["locality"]
        if address.get("postalCode"):
            item["postcode"] = address["postalCode"]
        item["country"] = feature["countryCode"]
        item["lat"] = feature["location"]["lat"]
        item["lon"] = feature["location"]["lng"]
        item["extras"]["reservation:website"] = f"https://www.planity.com/{feature['slug']}"
        if feature.get("phoneNumber"):
            item["phone"] = feature["phoneNumber"]
        if hours := feature.get("openingHours"):
            oh = OpeningHours()
            oh.add_ranges_from_string(hours)
            for day in DAYS:
                if not oh.day_hours.get(day):
                    oh.set_closed(day)
            item["opening_hours"] = oh
        category = self.type_categories.get(feature.get("mainType"))
        if category is None:
            category = next(
                (self.type_categories[t] for t in (feature.get("types") or "").split(",") if t in self.type_categories),
                None,
            )
        if category is None:
            return
        apply_category(category, item)
        yield item
