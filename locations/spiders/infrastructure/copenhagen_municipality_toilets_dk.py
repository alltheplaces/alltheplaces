from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider
from locations.licenses import Licenses


class CopenhagenMunicipalityToiletsDKSpider(JSONBlobSpider):
    name = "copenhagen_municipality_toilets_dk"
    item_attributes = {"operator": "Københavns Kommune", "operator_wikidata": "Q504125", "nsi_id": "N/A"}
    dataset_attributes = Licenses.CC0.value | {
        "attribution:name": "Københavns Kommune",
        "attribution:website": "https://www.opendata.dk/city-of-copenhagen/toiletter-tmf",
    }
    allowed_domains = ["wfs-kbhkort.kk.dk"]
    start_urls = [
        "https://wfs-kbhkort.kk.dk/k101/ows?service=WFS&version=1.0.0&request=GetFeature&typeName=k101:toilet_puma_agg_tmf_kk&outputFormat=json&SRSNAME=EPSG:4326"
    ]
    locations_key = "features"
    custom_settings = {"DOWNLOAD_TIMEOUT": 120}

    def pre_process_data(self, feature: dict) -> None:
        feature.update(feature.pop("properties"))

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        # Not in service yet
        if feature["status"] == "IkkeSatIDriftEndnu":
            return
        # "id" looks like a row number in an aggregated view; coordinates should be more stable.
        item["ref"] = "{},{}".format(*feature["geometry"]["coordinates"])
        # Several units at one place are merged into one record, with their values joined by ";".
        item["street_address"] = feature["vejnavn_husnummer"].split(";")[0]
        item["postcode"], item["city"] = feature["postnummer"].split(";")[0].split(" ", 1)
        item["extras"]["description"] = feature["toilet_lokalitet"].strip(";").split(";")[0]
        if feature["aabningstid_doegn"] == "Døgnåbent" and feature["aabningsperiode"] == "Helårsåbent":
            item["opening_hours"] = "24/7"
        apply_category(Categories.TOILETS, item)
        apply_yes_no(Extras.WHEELCHAIR, item, feature["handicapadgang"] == "Ja", False)
        if feature["toilet_betegnelse"] == "Pissoir":
            item["extras"]["toilets:position"] = "urinal"
        yield item
