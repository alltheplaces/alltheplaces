from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.opendatasoft_explore import OpendatasoftExploreSpider

SUPPORTS = {
    "Candélabre": "pole",
    "Mât": "pole",
    "Console": "wall_mounted",
    "Applique": "wall_mounted",
    "Projecteur": None,
    "Lanterne": None,
    "Sol": "ground",
    "Borne": "ground",
}

LIGHT_METHODS = {
    "Diodes Electroluminescentes": "LED",
    "Lampe sodium basse pression": "low_pressure_sodium",
    "Lampe sodium haute pression existante": "high_pressure_sodium",
    "Lampe sodium haute pression substituée": "high_pressure_sodium",
    "Lampe à iodures métalliques": "metal-halide",
    "Lampe Cosmopolis": "metal-halide",
    "Tube fluorescent": "fluorescent",
    "Lampe ballon fluorescent": "mercury",
    "Lampe induction": "induction",
}


class VilleDeParisStreetLampsFRSpider(OpendatasoftExploreSpider):
    name = "ville_de_paris_street_lamps_fr"
    item_attributes = {"operator": "Ville de Paris", "operator_wikidata": "Q90", "nsi_id": "N/A"}
    dataset_attributes = OpendatasoftExploreSpider.dataset_attributes | {
        "license": "Open Database License",
        "license:website": "https://opendatacommons.org/licenses/odbl/",
        "license:wikidata": "Q1224853",
        "attribution": "required",
        "attribution:name": "Ville de Paris",
    }
    api_endpoint = "https://opendata.paris.fr/api/explore/v2.1/"
    dataset_id = "eclairage-public"

    def parse_dataset_records(self, response: TextResponse) -> Iterable[Feature]:
        # One record per light source, several of them can hang on the same pole.
        supports = {}
        for feature in response.json()["features"]:
            supports.setdefault(feature["properties"]["cod_ouvrag"], []).append(feature)

        for ref, lights in supports.items():
            properties = lights[0]["properties"]
            # Tunnel and gallery lighting, RATP doors and temporary lights are not street lamps.
            if properties["lib_ouvrag"] not in SUPPORTS:
                continue
            item = Feature(ref=ref, geometry=lights[0]["geometry"])
            apply_category(Categories.STREET_LAMP, item)
            if support := SUPPORTS[properties["lib_ouvrag"]]:
                item["extras"]["support"] = support
            else:
                item["extras"].pop("support")
            item["extras"]["light:count"] = str(len(lights))
            if method := LIGHT_METHODS.get(properties["lampe_famille"]):
                item["extras"]["light:method"] = method
            if properties["support_hauteur"] not in (None, "None", "0.0"):
                item["extras"]["height"] = properties["support_hauteur"]
            yield item
