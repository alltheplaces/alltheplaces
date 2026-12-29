from typing import Iterable

from scrapy import Request, Selector
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours, sanitise_day
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider
from locations.pipelines.address_clean_up import merge_address_lines

COUNTRIES = [
    "AU",
    "AT",
    "BE",
    "BR",
    "CA",
    "CL",
    "CN",
    "CO",
    "DO",
    "FR",
    "DE",
    "GR",
    "HK",
    "IN",
    "ID",
    "IL",
    "IT",
    "JP",
    "KW",
    "MO",
    "MY",
    "MX",
    "MC",
    "NL",
    "NZ",
    "PE",
    "PH",
    "PT",
    "PR",
    "SA",
    "SG",
    "KR",
    "ES",
    "CH",
    "TW",
    "TH",
    "TR",
    "AE",
    "GB",
    "US",
]


class GoldenGooseSpider(JSONBlobSpider):
    name = "golden_goose"
    item_attributes = {"brand": "Golden Goose", "brand_wikidata": "Q28224724"}
    start_urls = [
        f"https://www.goldengoose.com/on/demandware.store/Sites-ggdb-na-Site/en_US/Stores-FindStores?showMap=true&country={country}"
        for country in COUNTRIES
    ]
    locations_key = "stores"
    custom_settings = {"ROBOTSTXT_OBEY": False}

    def parse(self, response):
        if not response.url.endswith("country=FR"):
            yield from super().parse(response)
            return

        # The French catalogue has local links but omits some stores.
        yield Request(
            response.url.replace("ggdb-na-Site/en_US", "ggdb-emea-Site/fr_FR"),
            callback=self.parse_french_links,
            cb_kwargs={"stores": self.extract_json(response)},
            errback=self.use_original_links,
        )

    def parse_french_links(self, response, stores):
        links = {store["ID"]: store["storeDetailsLink"] for store in self.extract_json(response)}
        for store in stores:
            if store["ID"] in links:
                store["storeDetailsLink"] = links[store["ID"]]
        yield from self.parse_feature_array(response, stores)

    def use_original_links(self, failure):
        from scrapy.http import TextResponse

        yield from self.parse_feature_array(TextResponse(failure.request.url), failure.request.cb_kwargs["stores"])

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        item["branch"] = item.pop("name").removeprefix("GGDB").lstrip("/ ")
        item["street_address"] = merge_address_lines(
            [feature.get("buildingName"), feature.get("address2") or feature.get("address1")]
        )
        item["website"] = response.urljoin(feature["storeDetailsLink"])
        if hours_html := feature.get("storeHours"):
            oh = OpeningHours()
            for comment in Selector(text=hours_html).xpath("//comment()"):
                day = sanitise_day(comment.xpath("string(.)").get())
                time_range = comment.xpath("following::text()[normalize-space()][1]").get()
                if not day or not time_range:
                    continue
                time_range = time_range.strip().removesuffix("<")
                if time_range.upper() == "CLOSED":
                    oh.set_closed(day)
                else:
                    open_time, close_time = time_range.replace("–", "-").split("-")
                    oh.add_range(day, open_time.strip(), close_time.strip(), time_format=["%I:%M%p", "%H:%M%p"])
            item["opening_hours"] = oh
        apply_category(Categories.SHOP_SHOES, item)
        yield item
