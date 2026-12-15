from typing import Iterable

from scrapy import Request
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class GuinotFRSpider(StructuredDataSpider):
    name = "guinot_fr"
    item_attributes = {"brand": "Guinot", "brand_wikidata": "Q123408957"}
    allowed_domains = ["guinot.com"]
    start_urls = [
        "https://guinot.com/apps/instituts/api/search?type=affilie",
        "https://guinot.com/apps/instituts/api/search?type=preaffilie",
    ]
    wanted_types = ["BeautySalon"]
    search_for_facebook = False
    search_for_twitter = False

    def parse(self, response: Response) -> Iterable[Request]:
        for feature in response.json().get("features", []):
            props = feature.get("properties") or {}
            url = props.get("url")
            if not url:
                continue
            yield Request(
                response.urljoin(url),
                callback=self.parse_sd,
                meta={"store_id": props.get("id")},
            )

    def post_process_item(self, item: Feature, response: Response, ld_data: dict, **kwargs) -> Iterable[Feature]:
        store_id = response.meta.get("store_id")
        item["ref"] = str(store_id) if store_id else response.url.rstrip("/").split("/")[-1].split("-")[0]

        street = item.get("street_address")
        if street and "," in street:
            parts = [part.strip() for part in street.split(",") if part.strip()]
            deduped: list[str] = []
            seen: set[str] = set()
            for part in parts:
                key = part.casefold()
                if key not in seen:
                    seen.add(key)
                    deduped.append(part)
            item["street_address"] = ", ".join(deduped)

        apply_category(Categories.SHOP_BEAUTY, item)
        item["extras"]["beauty"] = "skin_care"
        yield item
