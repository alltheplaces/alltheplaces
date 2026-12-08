from collections.abc import Iterable
from typing import ClassVar, Final, Self

from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.arcgis_feature_server import ArcGISFeatureServerSpider


class BaltimoreMDFireStationsUS(ArcGISFeatureServerSpider):
    name: ClassVar[str] = "baltimore_md_fire_stations_us"
    field_names: ClassVar[list[str]] = [
        "address",
        "city",
        "cntct_phn",
        "nghbrhd",
        "OBJECTID",
        "state",
        "units_all",
        "url",  # Currently seems to be blank
        "zipcode",
    ]
    item_attributes: ClassVar[dict[str, str]] = {
        "brand": "Baltimore City Fire Department",
        "brand_wikidata": "Q4852814",
        "operator": "Baltimore City Fire Department",
        "operator_wikidata": "Q4852814",
        "country": "US",
    }
    host: ClassVar[str] = "services1.arcgis.com"
    context_path: ClassVar[str] = "UWYHeuuJISiGmgXx/arcgis"
    service_id: ClassVar[str] = "Fire_Stations1"
    layer_id: ClassVar[str] = "0"

    def pre_process_data(self: Self, feature: dict) -> None:
        """Tweaks data for DictParser by fixing some fields"""
        # Phone numbers are all 410-396-xxxx or 410-545-xxxx but don't list area codes (?)
        phone: Final[str] = feature.pop("cntct_phn", "")
        if isinstance(phone, str) and phone.startswith(("396", "545")):
            feature["phone"] = f"410-{phone}"

        # Street address includes the ZIP at the end
        feature["address"] = feature["address"].removesuffix(feature["zipcode"]).strip()

        # Put the neighborhood in the name
        feature["name"] = f"Baltimore City Fire Department ({feature['nghbrhd']})"

    def post_process_item(self: Self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        """Some spider-specific manipulation"""
        item["extras"]["units"] = feature.pop("units_all")
        item["branch"] = feature["nghbrhd"]
        item["ref"] = str(feature["OBJECTID"])

        # Fixed values:
        if item["facebook"] is None or not item["facebook"].strip():
            item["facebook"] = "https://www.facebook.com/BaltimoreFire/"
        if item["twitter"] is None or not item["twitter"].strip():
            item["twitter"] = "@BaltimoreFire"
        if item["website"] is None or not item["website"].strip():
            item["website"] = "https://www.baltimorecity.gov/fire"

        apply_category(Categories.FIRE_STATION, item)
        yield item
