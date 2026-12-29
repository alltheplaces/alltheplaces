import re
from urllib.parse import urlsplit

from locations.categories import Categories, apply_category
from locations.items import set_closed
from locations.storefinders.rio_seo import RioSeoSpider


class LevisSpider(RioSeoSpider):
    name = "levis"
    end_point = "https://maps.levi.com"
    COUNTRY_LOCALES = {
        "AT": "de-at",
        "BE": "en-be",
        "CA": "en-ca",
        "CH": "de-ch",
        "DE": "de-de",
        "DK": "da-dk",
        "ES": "es-es",
        "FI": "en-fi",
        "FR": "fr-fr",
        "GB": "en-gb",
        "IE": "en-ie",
        "IT": "it-it",
        "NL": "nl-nl",
        "NO": "en-no",
        "PL": "pl-pl",
        "US": "en-us",
    }

    def post_process_feature(self, item, location):
        apply_category(Categories.SHOP_CLOTHES, item)
        if (locale := self.COUNTRY_LOCALES.get(item.get("country"))) and (raw_url := location.get("url")):
            parts = urlsplit(raw_url)
            path = parts.path.lstrip("/")
            if not path.startswith(f"{locale}/"):
                item["website"] = f"{parts.scheme}://{parts.netloc}/{locale}/{path}"
        if (cleaned := re.sub(r"^closed\s*[-–—]\s*", "", item["name"], flags=re.IGNORECASE)) != item["name"]:
            item["name"] = cleaned
            set_closed(item)

        if item["name"].startswith("Dockers® "):
            item["brand"] = "Dockers"
            item["brand_wikidata"] = "Q538792"
        else:
            item["brand"] = "Levi's"
            item["brand_wikidata"] = "Q127962"

        item["branch"] = (
            item["name"].removeprefix(item["brand"]).removeprefix("® ").removeprefix("Factory ").removeprefix("Outlet ")
        )

        if location["Store Type_CS"] == "Levi's® Outlet":
            item["name"] = item["brand"] + " Outlet"
        else:
            item["name"] = item["brand"]

        if item.get("image") and "levis-banner.png" in item["image"]:
            # Generic brand image used instead of image of individual store.
            item.pop("image")

        yield item
