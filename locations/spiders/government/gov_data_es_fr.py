from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, Sport, add_sport, apply_category
from locations.items import Feature
from locations.licenses import Licenses
from locations.storefinders.opendatasoft_explore import OpendatasoftExploreSpider

# Equipment type code -> (category, sport). Types missing here (hiking loops,
# ski areas, airfields, natural sites, ...) are skipped.
TYPES = {
    "101": (Categories.LEISURE_SWIMMING_POOL, Sport.SWIMMING),  # Mixed swimming pool
    "102": (Categories.LEISURE_SWIMMING_POOL, Sport.SWIMMING),  # Sports swimming pool
    "103": (Categories.LEISURE_SWIMMING_POOL, None),  # Leisure pool
    "104": (Categories.LEISURE_SWIMMING_POOL, None),  # Diving pit
    "105": (Categories.LEISURE_SWIMMING_POOL, None),  # Scuba diving pit
    "201": (Categories.LEISURE_PITCH, Sport.BOULES),  # Boules
    "202": (Categories.LEISURE_PITCH, Sport.PETANQUE),  # Pétanque
    "203": (Categories.LEISURE_PITCH, Sport.BOULES),  # Traditional boules
    "301": (Categories.LEISURE_BOWLING_ALLEY, None),  # Bowling
    "409": (Categories.LEISURE_TRACK, Sport.KARTING),  # Karting
    "501": (Categories.LEISURE_PITCH, Sport.TENNIS),  # Tennis court
    "502": (Categories.LEISURE_PITCH, Sport.TENNIS),  # Other tennis court
    "601": (Categories.LEISURE_TRACK, Sport.CYCLING),  # Cycling track
    "604": (Categories.LEISURE_TRACK, Sport.CYCLING),  # BMX track
    "607": (Categories.LEISURE_TRACK, Sport.CYCLING),  # Velodrome
    "610": (Categories.LEISURE_TRACK, Sport.CYCLING),  # Pump track
    "802": (Categories.GYM, None),  # Weight training room
    "804": (Categories.LEISURE_FITNESS_STATION, None),  # Outdoor fitness
    "901": (Categories.LEISURE_PITCH, Sport.EQUESTRIAN),  # Riding arena
    "902": (Categories.LEISURE_PITCH, Sport.EQUESTRIAN),  # Dressage arena
    "903": (Categories.LEISURE_SPORTS_HALL, Sport.EQUESTRIAN),  # Indoor riding hall
    "904": (Categories.LEISURE_PITCH, Sport.EQUESTRIAN),  # Jumping course
    "905": (Categories.LEISURE_TRACK, Sport.EQUESTRIAN),  # Flat racing track
    "1001": (Categories.LEISURE_TRACK, Sport.ATHLETICS),  # Athletics stadium
    "1002": (Categories.LEISURE_PITCH, Sport.ATHLETICS),  # Throwing area
    "1003": (Categories.LEISURE_PITCH, Sport.ATHLETICS),  # Jumping area
    "1004": (Categories.LEISURE_TRACK, Sport.ATHLETICS),  # Standalone athletics track
    "1005": (Categories.LEISURE_TRACK, Sport.ATHLETICS),  # 2 to 4 lane athletics track
    "1105": (Categories.LEISURE_PITCH, Sport.TENNIS),  # Tennis practice wall
    "1201": (Categories.LEISURE_GOLF_COURSE, Sport.GOLF),  # Beginner golf course
    "1202": (Categories.LEISURE_GOLF_COURSE, Sport.GOLF),  # 18 hole golf course
    "1204": (Categories.LEISURE_GOLF_COURSE, Sport.GOLF),  # 9 hole golf course
    "1301": (Categories.LEISURE_FITNESS_STATION, None),  # Fitness trail
    "1401": (Categories.LEISURE_PITCH, Sport.ARCHERY),  # Archery range
    "1402": (Categories.LEISURE_PITCH, Sport.SHOOTING),  # Target shooting range
    "1403": (Categories.LEISURE_PITCH, Sport.SHOOTING),  # Clay shooting range
    "1501": (Categories.LEISURE_ICE_RINK, None),  # Ice rink
    "1503": (Categories.LEISURE_ICE_RINK, None),  # Leisure ice rink
    "1701": (Categories.LEISURE_PITCH, Sport.MULTI),  # Multi-sport court
    "1801": (Categories.LEISURE_SPORTS_HALL, Sport.MARTIAL_ARTS),  # Dojo
    "1901": (Categories.LEISURE_SPORTS_HALL, None),  # Gymnasium
    "2101": (Categories.LEISURE_SPORTS_HALL, Sport.BASKETBALL),  # Basketball hall
    "2107": (Categories.LEISURE_SPORTS_HALL, Sport.HANDBALL),  # Handball hall
    "2111": (Categories.LEISURE_SPORTS_HALL, Sport.TABLE_TENNIS),  # Table tennis hall
    "2113": (Categories.LEISURE_SPORTS_HALL, Sport.VOLLEYBALL),  # Volleyball hall
    "2118": (Categories.LEISURE_PITCH, Sport.PADEL),  # Padel court
    "2119": (Categories.LEISURE_PITCH, Sport.BADMINTON),  # Badminton court
    "2128": (Categories.LEISURE_PITCH, Sport.SOCCER),  # Five-a-side football
    "2402": (Categories.LEISURE_SWIMMING_AREA, Sport.SWIMMING),  # Bathing area
    "2417": (Categories.MARINA, None),  # Marina
    "2420": (Categories.LEISURE_FISHING, None),  # Fishing spot
    "2603": (Categories.LEISURE_PITCH, Sport.SKATEBOARD),  # Skatepark
    "2701": (Categories.LEISURE_PITCH, Sport.CLIMBING),  # Climbing wall
    "2702": (Categories.LEISURE_SPORTS_HALL, Sport.CLIMBING),  # Bouldering hall
    "2801": (Categories.LEISURE_PITCH, None),  # Mixed field
    "2802": (Categories.LEISURE_PITCH, Sport.SOCCER),  # Football pitch
    "2803": (Categories.LEISURE_PITCH, Sport.RUGBY),  # Rugby pitch
    "2804": (Categories.LEISURE_PITCH, Sport.AMERICAN_FOOTBALL),  # American football pitch
    "2805": (Categories.LEISURE_PITCH, Sport.RUGBY),  # Rugby league pitch
    "2806": (Categories.LEISURE_PITCH, Sport.BASEBALL),  # Baseball field
    "2808": (Categories.LEISURE_PITCH, Sport.CRICKET),  # Cricket pitch
    "2901": (Categories.LEISURE_PITCH, Sport.BASKETBALL),  # Basketball court
    "2902": (Categories.LEISURE_PITCH, Sport.BEACH_VOLLEYBALL),  # Beach volleyball court
    "2903": (Categories.LEISURE_PITCH, Sport.HANDBALL),  # Handball court
    "2904": (Categories.LEISURE_PITCH, Sport.VOLLEYBALL),  # Volleyball court
    "2905": (Categories.LEISURE_PITCH, Sport.BASKETBALL),  # 3x3 basketball court
    "2908": (Categories.LEISURE_PITCH, Sport.SOCCER),  # Outdoor futsal pitch
    "2909": (Categories.LEISURE_PITCH, Sport.SOCCER),  # Five-a-side football pitch
}


class GovDataEsFRSpider(OpendatasoftExploreSpider):
    name = "gov_data_es_fr"
    dataset_attributes = (
        OpendatasoftExploreSpider.dataset_attributes
        | Licenses.ETALAB2.value
        | {"attribution:name": "Ministère des Sports, Data ES"}
    )
    api_endpoint = "https://equipements.sports.gouv.fr/api/explore/v2.1/"
    dataset_id = "data-es"
    field_names = [
        "equip_numero",
        "equip_nom",
        "equip_type_code",
        "inst_adresse",
        "inst_cp",
        "new_name",
        "inst_hs_bool",
        "equip_coordonnees",
    ]

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        if feature["equip_type_code"] not in TYPES or feature["inst_hs_bool"] == "Oui":
            return
        category, sport = TYPES[feature["equip_type_code"]]
        item["ref"] = feature["equip_numero"]
        item["name"] = feature["equip_nom"]
        item["street_address"] = feature["inst_adresse"]
        item["postcode"] = feature["inst_cp"]
        item["city"] = feature["new_name"]
        apply_category(category, item)
        if sport:
            add_sport(sport, item)
        yield item
