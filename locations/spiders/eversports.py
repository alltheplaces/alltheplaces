import re
import unicodedata
from typing import Any, AsyncIterator

from scrapy import Spider
from scrapy.http import JsonRequest, Response

from locations.categories import Categories, PaymentMethods, Sport, add_sport, apply_category, apply_yes_no
from locations.items import Feature, SocialMedia, set_closed, set_social_media
from locations.structured_data_spider import clean_facebook, clean_instagram

GRAPHQL_URL = "https://graphql-checkout-master.production.eversports.cloud/graphql"

ONLINE_OFFERINGS = {"VENUE_OFFERING_VIDEO", "VENUE_OFFERING_LIVESTREAM"}

AMENITY_MAPPING = {
    "VENUE_AMENITY_SANITARY": "toilets",
    "VENUE_AMENITY_AIR_CONDITIONING": "air_conditioning",
    "VENUE_AMENITY_CARDPAYMENT": PaymentMethods.CARDS,
}

# Marketplace TLD exceptions; all other countries use the lowercased country
# code (eversports.lu redirects to .com, eversports.li is parked, .mc doesn't exist).
COUNTRY_TLD = {
    "LU": "fr",
    "LI": "ch",
    "MC": "fr",
}

# Name-based category overrides. Only unambiguous facility-type keywords.
# Checked in order; first match wins. Default is Categories.GYM (fitness_centre).
# Dance schools/studios are fitness_centre + sport=dance, not leisure=dance
# (which is for social dance halls per OSM wiki).
NAME_CATEGORY_PATTERNS = [
    (
        r"tennisclub|tennis-club|tennishalle|tennispark|tennis park|tenniscenter|tennis center|tennisanlage"
        r"|padelzone|padelhalle|padel center|padelcenter|squash arena|badmintonhalle|badminton center",
        Categories.LEISURE_SPORTS_CENTRE,
    ),
    (
        r"minigolf|miniature.?golf",
        Categories.LEISURE_MINIATURE_GOLF,
    ),
    (
        r"golfclub|golf-club|golf range|golfrange|golfcenter|golf center|golfschule|golf school"
        r"|golfanlage|indoor.?golf|golfsimulator|golf lounge",
        Categories.LEISURE_GOLF_COURSE,
    ),
    (
        r"schwimmhalle|stadtbad|schwimmbad|schwimmzentrum|swimming pool|lehrschwimmhalle",
        Categories.LEISURE_SWIMMING_POOL,
    ),
    (
        r"soccerdome|soccerbox|soccercenter|soccer center|soccerworld|soccer world"
        r"|fußballhalle|fussballhalle|footballhalle|soccerhalle|soccer arena|soccerpark|soccer park",
        Categories.LEISURE_SPORTS_CENTRE,
    ),
    (
        r"kletterhalle|klettergym|kletter gym|boulderhalle|boulder gym|bouldering gym"
        r"|climbing gym|climbing hall|kletterzentrum|boulderzentrum|boulderwelt",
        Categories.LEISURE_SPORTS_CENTRE,
    ),
    (
        r"kampfsportschule|kampfsportcenter|kampfsport center|judoschule|karate.?dojo|boxclub|boxing club",
        Categories.LEISURE_SPORTS_CENTRE,
    ),
]

SPORT_MAPPING = {
    # Yoga variants not containing "yoga" in slug
    "vinyasa-flow": Sport.YOGA,
    "pranayama": Sport.YOGA,
    "hatha-vinyasa": Sport.YOGA,
    "yin-and-soundbath": Sport.YOGA,
    "ashtanga-led": Sport.YOGA,
    "prana-vinyasa-flow": Sport.YOGA,
    "kundalini-flow": Sport.YOGA,
    "slow-vinyasa": Sport.YOGA,
    "power-vinyasa": Sport.YOGA,
    # Pilates variants not containing "pilates" in slug
    "dynamic-reformer": Sport.PILATES,
    "reformer-with-tablet": Sport.PILATES,
    # Racket sports
    "tennis": Sport.TENNIS,
    "padel": Sport.PADEL,
    "pickleball": Sport.PICKLEBALL,
    "badminton": Sport.BADMINTON,
    "tischtennis": Sport.TABLE_TENNIS,
    "squash": Sport.SQUASH,
    # Martial arts
    "boxing": Sport.BOXING,
    "boxen": Sport.BOXING,
    "karate": Sport.KARATE,
    "judo": Sport.JUDO,
    "taekwondo": Sport.TAEKWONDO,
    "kickboxing": Sport.KICKBOXING,
    "kickboxen": Sport.KICKBOXING,
    "aikido": Sport.AIKIDO,
    "hapkido": Sport.HAPKIDO,
    "muay-thai": Sport.MARTIAL_ARTS,
    "brazilian-jiu-jitsu": Sport.MARTIAL_ARTS,
    "jiu-jitsu": Sport.MARTIAL_ARTS,
    "mixed-martial-arts": Sport.MARTIAL_ARTS,
    "krav-maga": Sport.MARTIAL_ARTS,
    "kampfsport": Sport.MARTIAL_ARTS,
    # Dance (substring matching handles most dance variants; explicit entries only
    # needed when the target differs from what substring matching would produce)
    "poledance": Sport.POLE_DANCE,
    "pole-dance": Sport.POLE_DANCE,
    "dance-fitness": Sport.FITNESS,
    "danse-fitness": Sport.FITNESS,
    "tango": Sport.DANCE,
    "twerken": Sport.DANCE,
    "hip-hop": Sport.DANCE,
    "hip-hop-fusion": Sport.DANCE,
    "female-hiphop": Sport.DANCE,
    "kindergeburtstag-hiphop": Sport.DANCE,
    "heels": Sport.DANCE,
    "floorwork": Sport.DANCE,
    # Pole fitness vs pole dance — explicit mappings required (no substring shortcut)
    "pole-sport": Sport.FITNESS,
    "polesport": Sport.FITNESS,
    "power-pole": Sport.FITNESS,
    "pole-conditioning": Sport.FITNESS,
    "pole-handstand": Sport.FITNESS,
    "heels-pole": Sport.POLE_DANCE,
    "pole-heels": Sport.POLE_DANCE,
    "pole-contempo": Sport.POLE_DANCE,
    "pole-flow": Sport.POLE_DANCE,
    "exotic-pole": Sport.POLE_DANCE,
    "flying-pole": Sport.POLE_DANCE,
    "pole-special": Sport.POLE_DANCE,
    "spinning-pole": Sport.POLE_DANCE,
    "open-pole": Sport.POLE_DANCE,
    "pole-straps": Sport.POLE_DANCE,
    # Aerial arts
    "aerial-hoop": Sport.POLE_DANCE,
    "aerial-silk": Sport.POLE_DANCE,
    "aerial-rope": Sport.POLE_DANCE,
    "aerial-straps": Sport.POLE_DANCE,
    "aerial-artistry": Sport.POLE_DANCE,
    "aerial-akrobatik": Sport.GYMNASTICS,
    "aerial-hammock": Sport.FITNESS,
    "aerial-sling": Sport.FITNESS,
    "aerial-stretching": Sport.FITNESS,
    # Fitness
    "fitness": Sport.FITNESS,
    "hiit": Sport.FITNESS,
    "bootcamp": Sport.FITNESS,
    "krafttraining": Sport.FITNESS,
    "kraft-ausdauer-training": Sport.FITNESS,
    "funktionelles-training": Sport.FITNESS,
    "functional-fitness": Sport.FITNESS,
    "zirkeltraining": Sport.FITNESS,
    "gruppentraining": Sport.FITNESS,
    "personal-training": Sport.FITNESS,
    "crossfit": Sport.CROSSFIT,
    "calisthenics": Sport.FITNESS,
    "callanetics": Sport.FITNESS,
    "gymnastik": Sport.GYMNASTICS,
    "turnen": Sport.GYMNASTICS,
    "gymnastics": Sport.GYMNASTICS,
    "childrens-gymnastics": Sport.GYMNASTICS,
    "parent-child-gymnastics": Sport.GYMNASTICS,
    "babys-gymnastics": Sport.GYMNASTICS,
    "rhythmic-gymnastics": Sport.GYMNASTICS,
    "apparatus-gymnastics": Sport.GYMNASTICS,
    "olympic-weight-lifting": Sport.WEIGHTLIFTING,
    "powerlifting": Sport.POWERLIFTING,
    # Other sports with direct OSM values
    "climbing": Sport.CLIMBING,
    "klettern": Sport.CLIMBING,
    "bouldern": Sport.CLIMBING,
    "swimming": Sport.SWIMMING,
    "schwimmen": Sport.SWIMMING,
    "cycling": Sport.CYCLING,
    "spinning": Sport.CYCLING,
    "radfahren": Sport.CYCLING,
    "running": Sport.RUNNING,
    "laufen": Sport.RUNNING,
    "golf": Sport.GOLF,
    "minigolf": Sport.MINIATURE_GOLF,
    "fussball": Sport.SOCCER,
    "football": Sport.SOCCER,
    "soccer": Sport.SOCCER,
    "hockey": Sport.HOCKEY,
    "curling": Sport.CURLING,
    "darts": Sport.DARTS,
    "rowing": Sport.ROWING,
    "softball": Sport.SOFTBALL,
    "lacrosse": Sport.LACROSSE,
    "paintball": Sport.PAINTBALL,
    "teqball": Sport.TEQBALL,
    "freerunning": Sport.PARKOUR,
    # Fitness-like activities (broad fitness mapping)
    "stretching": Sport.FITNESS,
    "mobility": Sport.FITNESS,
    "rueckenfit": Sport.FITNESS,
    "faszientraining": Sport.FITNESS,
    "hyrox": Sport.FITNESS,
    "beckenboden-training": Sport.FITNESS,
    "bauch-beine-po": Sport.FITNESS,
    "renforcement-musculaire": Sport.FITNESS,
    "core": Sport.FITNESS,
    "cardio": Sport.FITNESS,
    "workout": Sport.FITNESS,
    "handstand": Sport.FITNESS,
    "outdoorfitness": Sport.FITNESS,
    "kleingruppentraining": Sport.FITNESS,
    "somatic-flow": Sport.FITNESS,
    "qi-gong": Sport.FITNESS,
    "etirementsassouplissements": Sport.FITNESS,
    "entrainement-complet-resistance": Sport.FITNESS,
    "kids-activities": Sport.FITNESS,
    "atemarbeit": Sport.FITNESS,
    "fitnessstudio": Sport.FITNESS,
    "rueckbildungsgymnastik": Sport.FITNESS,
    "pre-postnatales-training": Sport.FITNESS,
    "sport-fuer-schwangere": Sport.FITNESS,
    "bodywork": Sport.FITNESS,
    "koerperarbeit": Sport.FITNESS,
    "functional-training": Sport.FITNESS,
    "kindersport": Sport.FITNESS,
    "bodyweight-training": Sport.FITNESS,
    "crosstraining": Sport.FITNESS,
    "gesundheitstraining": Sport.FITNESS,
    "rueckengymnastik": Sport.FITNESS,
    "fitness-and-beckenbodentraining": Sport.FITNESS,
    "fullbody": Sport.FITNESS,
    "mama-workout": Sport.FITNESS,
    "athletik-training": Sport.FITNESS,
    "gruppen-workout": Sport.FITNESS,
    "einzeltraining": Sport.FITNESS,
    "private-training": Sport.FITNESS,
    "kindertraining": Sport.FITNESS,
    "full-body-workout": Sport.FITNESS,
    "bodyfit": Sport.FITNESS,
    "seniorengymnastik": Sport.FITNESS,
    "frauentraining": Sport.FITNESS,
    "bodyart": Sport.FITNESS,
    "gesundheitssport": Sport.FITNESS,
    "ems-training": Sport.FITNESS,
    "aquafitness": Sport.FITNESS,
    "body-toning": Sport.FITNESS,
    "schwangerschaftsgymnastik": Sport.FITNESS,
    "tabata": Sport.FITNESS,
    "beckenboden-rueckenfit": Sport.FITNESS,
    "bodyandmind": Sport.FITNESS,
    "deepwork": Sport.FITNESS,
    "interval-training": Sport.FITNESS,
    "beckenbodentraining": Sport.FITNESS,
    "animal-flow": Sport.FITNESS,
    "koordinationstraining": Sport.FITNESS,
    "myofasziales-training": Sport.FITNESS,
    "bodybuilding": Sport.FITNESS,
    "fussgymnastik": Sport.FITNESS,
    "aqua-training": Sport.FITNESS,
    # Sport variant slugs (indoor/outdoor/court-type variants)
    "padel-outdoor": Sport.PADEL,
    "padel-indoor": Sport.PADEL,
    "padel-and-pickleball": Sport.PADEL,
    "mini-padel": Sport.PADEL,
    "pickleball-indoor": Sport.PICKLEBALL,
    "pickleball-outdoor": Sport.PICKLEBALL,
    "tennis-outdoor": Sport.TENNIS,
    "tennis-indoor": Sport.TENNIS,
    "tennis-aussenplaetze": Sport.TENNIS,
    "tennis-hallenplaetze": Sport.TENNIS,
    "tennis-freiplaetze": Sport.TENNIS,
    "tennistraining": Sport.TENNIS,
    "minitennis": Sport.TENNIS,
    "beachtennis": Sport.TENNIS,
    "indoor-golf": Sport.GOLF,
    "golfsimulator": Sport.GOLF,
    "driving-range": Sport.GOLF,
    "eishockey": Sport.ICE_HOCKEY,
    "inlinehockey": Sport.HOCKEY,
    "eisstockschiessen": Sport.ICE_STOCK,
    "basketball": Sport.BASKETBALL,
    "beachvolleyball": Sport.BEACH_VOLLEYBALL,
    "indoor-beachvolleyball": Sport.BEACH_VOLLEYBALL,
    "outdoor-beachvolleyball": Sport.BEACH_VOLLEYBALL,
    "volleyball": Sport.VOLLEYBALL,
    "handball": Sport.HANDBALL,
    "beachhandball": Sport.HANDBALL,
    "eislaufen": Sport.ICE_SKATING,
    "leichtathletik": Sport.ATHLETICS,
    "sportschiessen": Sport.SHOOTING,
    "schiesstraining": Sport.SHOOTING,
    "billard": Sport.BILLIARDS,
    "trampolinspringen": Sport.TRAMPOLINE,
    "trampolintraining": Sport.TRAMPOLINE,
    "trampolin": Sport.TRAMPOLINE,
    "jumping": Sport.TRAMPOLINE,
    "jumping-fitness": Sport.TRAMPOLINE,
    "selbstverteidigung": Sport.MARTIAL_ARTS,
    "self-defense": Sport.MARTIAL_ARTS,
    "thaiboxen": Sport.BOXING,
    "k1-boxen": Sport.KICKBOXING,
    "fitboxen": Sport.BOXING,
    "cardio-kickboxing": Sport.KICKBOXING,
    "kung-fu": Sport.MARTIAL_ARTS,
    "indoor-cycling": Sport.CYCLING,
    "rhythm-cycling": Sport.CYCLING,
    "bike": Sport.CYCLING,
    "mountainbiken": Sport.CYCLING,
    "aquabike": Sport.CYCLING,
    "trailrunning": Sport.RUNNING,
    "slow-jogging": Sport.RUNNING,
    "walking": Sport.RUNNING,
    "aktiv-walking": Sport.RUNNING,
    "schwimmen-mit-trainer": Sport.SWIMMING,
    "kinderschwimmen": Sport.SWIMMING,
    "babyschwimmen": Sport.SWIMMING,
    "sportschwimmen": Sport.SWIMMING,
    "freizeitschwimmen": Sport.SWIMMING,
    "aquagym": Sport.SWIMMING,
    "aquajogging": Sport.SWIMMING,
    "rudern": Sport.ROWING,
    "segeln": Sport.SAILING,
    "tauchen": Sport.DIVING,
    "reiten": Sport.EQUESTRIAN,
    "skifahren": Sport.SKIING,
    "langlaufen": Sport.CROSS_COUNTRY_SKIING,
    "bogenschiessen": Sport.ARCHERY,
    "archery": Sport.ARCHERY,
    "american-football": Sport.AMERICAN_FOOTBALL,
    "bubblesoccer": Sport.SOCCER,
    "beachsoccer": Sport.SOCCER,
    "beachfussball": Sport.SOCCER,
    "fussball-indoor": Sport.SOCCER,
    "fussball-outdoor": Sport.SOCCER,
    "fussballtraining": Sport.SOCCER,
    "fussball-5-vs-5": Sport.SOCCER,
    "torwarttraining": Sport.SOCCER,
    "speed-badminton": Sport.BADMINTON,
    "interactive-squash": Sport.SQUASH,
    "isquash": Sport.SQUASH,
    "indoor-klettern": Sport.CLIMBING,
    "kletternbouldern": Sport.CLIMBING,
    "kanufahren": Sport.CANOE,
    "sup-stand-up-paddling": Sport.SWIMMING,
    "surfen": Sport.SURFING,
    "windsurfen": Sport.WINDSURFING,
    "wingsurfenfoilen": Sport.WINDSURFING,
    "kitesurfing": Sport.KITESURFING,
    "wasserski": Sport.WATER_SKI,
    "wasserball": Sport.WATER_POLO,
    "skateboarding": Sport.SKATEBOARD,
    "surfskate": Sport.SKATEBOARD,
    "ultimate-frisbee": Sport.ULTIMATE,
    "wandern": Sport.HIKING,
    "bowling": Sport.TENPIN,
    "vip-bowling": Sport.TENPIN,
    "tai-chi": Sport.MARTIAL_ARTS,
    "wing-chun": Sport.MARTIAL_ARTS,
    "wing-tsun": Sport.MARTIAL_ARTS,
    "biathlon": Sport.BIATHLON,
    "cricket": Sport.CRICKET,
    "cricket-indoor": Sport.CRICKET,
    # Additional sport mappings
    "capoeira": Sport.MARTIAL_ARTS,
    "kampfkunst": Sport.MARTIAL_ARTS,
    "lagree": Sport.PILATES,
    "bubblesports": Sport.SOCCER,
    "trampoline-fitness": Sport.TRAMPOLINE,
    "wakeboard": Sport.WAKEBOARDING,
    "kart": Sport.KARTING,
    "skaten": Sport.SKATEBOARD,
    "munz-floor": Sport.FITNESS,
    "cantienicar-methode": Sport.FITNESS,
    "cantienica-training": Sport.FITNESS,
    "cantienicar-online": Sport.FITNESS,
    "akrobatik": Sport.GYMNASTICS,
    "kettlebell": Sport.FITNESS,
}

# Sport slugs that indicate a specific facility type when they are the ONLY sports
GOLF_SLUGS = {"golf", "indoor-golf", "golfsimulator", "driving-range"}
MINIATURE_GOLF_SLUGS = {"minigolf", "miniature-golf", "mini-golf"}
SWIMMING_SLUGS = {
    "schwimmen",
    "swimming",
    "sportschwimmen",
    "kinderschwimmen",
    "babyschwimmen",
    "freizeitschwimmen",
    "schwimmen-mit-trainer",
}
# Pre-compile name category patterns
_COMPILED_NAME_PATTERNS = [(re.compile(p, re.IGNORECASE), cat) for p, cat in NAME_CATEGORY_PATTERNS]


def clean_website(website: str | None) -> str | None:
    if not website:
        return None
    if "@" in website:
        return None
    if not website.startswith(("http://", "https://")):
        website = f"https://{website}"
    if "xn--" in website:
        return None
    return website


def _normalize_name(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn").casefold().strip()


def clean_social_media(url: str | None, platform: str) -> str | None:
    if not url:
        return None
    cleaner = clean_facebook if platform == "facebook" else clean_instagram
    if result := cleaner(url):
        # Drop ephemeral/invalid Facebook paths
        if platform == "facebook" and any(
            p in result for p in ("/share/", "/photo", "/events", "/posts", "/watch", "/reel")
        ):
            return None
        return result
    # Bare handle without domain, e.g. "http://handle" or "http://@handle"
    if url.startswith("http") and f"{platform}.com" not in url:
        handle = url.split("://", 1)[-1].lstrip("@#").strip()
        if handle and " " not in handle and "/" not in handle and "#" not in handle and len(handle) <= 100:
            return f"https://www.{platform}.com/{handle}"
    return None


def map_sport(slug: str) -> Sport | None:
    slug_lower = slug.lower()
    # Explicit mappings take priority over substring matching.
    if result := SPORT_MAPPING.get(slug_lower):
        return result
    # Substring matches only for unambiguous activity types with many spelling variants.
    if "yoga" in slug_lower:
        return Sport.YOGA
    if "pilates" in slug_lower:
        return Sport.PILATES
    if "barre" in slug_lower:
        return Sport.FITNESS
    if "aerobic" in slug_lower:
        return Sport.AEROBICS
    if any(d in slug_lower for d in ("dance", "tanz", "danse", "ballet", "zumba")):
        return Sport.DANCE
    return None


CLASS_ONLY_SPORTS = {
    Sport.FITNESS,
    Sport.YOGA,
    Sport.PILATES,
    Sport.DANCE,
    Sport.POLE_DANCE,
    Sport.AEROBICS,
    Sport.CROSSFIT,
    Sport.GYMNASTICS,
}


def detect_category(offerings: set, sport_slugs: list, name: str) -> Categories:
    has_fields = "VENUE_OFFERING_SPORTS_FIELDS" in offerings
    has_class = "VENUE_OFFERING_CLASS_ACTIVITY" in offerings
    slugs_lower = {s.lower() for s in sport_slugs}

    # Some venues misdeclare SPORTS_FIELDS when they only offer classes.
    if has_fields and not has_class and slugs_lower:
        if all(map_sport(s) in CLASS_ONLY_SPORTS or "medit" in s for s in slugs_lower):
            has_fields, has_class = False, True

    if has_fields and not has_class:
        if slugs_lower <= GOLF_SLUGS:
            return Categories.LEISURE_GOLF_COURSE
        if slugs_lower <= MINIATURE_GOLF_SLUGS:
            return Categories.LEISURE_MINIATURE_GOLF
        if slugs_lower <= SWIMMING_SLUGS:
            return Categories.LEISURE_SWIMMING_POOL
        return Categories.LEISURE_SPORTS_CENTRE

    if has_class and not has_fields:
        return Categories.GYM

    if has_fields and has_class:
        return Categories.LEISURE_SPORTS_CENTRE

    # Neither offering type: fall back to name patterns
    for pattern, category in _COMPILED_NAME_PATTERNS:
        if pattern.search(name):
            return category
    return Categories.GYM


class EversportsSpider(Spider):
    name = "eversports"
    allowed_domains = ["eversports.cloud"]

    async def start(self) -> AsyncIterator[JsonRequest]:
        query = """
        query {
            venueSearch(filters: {boundingBox: {northEast: {latitude: 56.0, longitude: 18.0}, southWest: {latitude: 35.0, longitude: -10.0}}}) {
                edges {
                    node {
                        id
                        name
                        slug
                        address
                        offerings
                        amenities
                        location { latitude longitude city zip country }
                        company { name }
                        sports { slug }
                    }
                }
            }
        }
        """
        yield JsonRequest(url=GRAPHQL_URL, data={"query": query}, callback=self.parse_venues)

    def parse_venues(self, response: Response, **kwargs: Any) -> Any:
        self.venues = {}
        for edge in response.json()["data"]["venueSearch"]["edges"]:
            node = edge["node"]
            offerings = set(node.get("offerings", []))
            if offerings and offerings <= ONLINE_OFFERINGS:
                continue
            self.venues[node["id"]] = node

        ids = list(self.venues.keys())
        for i in range(0, len(ids), 500):
            parts = [
                f'v{j}: venue(venueId: "{vid}") {{ id contact {{ email telephone website facebook instagram }} images {{ small }} }}'
                for j, vid in enumerate(ids[i : i + 500])
            ]
            yield JsonRequest(
                url=GRAPHQL_URL,
                data={"query": "query { " + " ".join(parts) + " }"},
                callback=self.parse_contacts,
            )

    def parse_contacts(self, response: Response, **kwargs: Any) -> Any:
        for key, venue_data in response.json()["data"].items():
            if not key.startswith("v") or not venue_data:
                continue
            basic = self.venues.get(venue_data["id"])
            if not basic:
                continue
            yield self.process_venue(basic, venue_data)

    def process_venue(self, basic: dict, venue_data: dict) -> Feature:
        loc = basic["location"]
        contact = venue_data.get("contact") or {}
        name = basic["name"]
        operator = (basic.get("company") or {}).get("name")

        item = Feature(
            ref=basic["id"],
            name=name,
            lat=loc.get("latitude"),
            lon=loc.get("longitude"),
            city=loc.get("city"),
            postcode=loc.get("zip"),
            country=loc.get("country"),
            phone=contact.get("telephone"),
            email=contact.get("email"),
            website=clean_website(contact.get("website")),
            addr_full=basic.get("address"),
        )

        if operator and _normalize_name(operator) != _normalize_name(name):
            item["operator"] = operator

        if name.endswith(" (closed)"):
            item["name"] = name.removesuffix(" (closed)")
            set_closed(item)

        if (country := loc.get("country")) and (slug := basic.get("slug")):
            tld = COUNTRY_TLD.get(country, country.lower())
            item["extras"]["reservation:website"] = f"https://www.eversports.{tld}/s/{slug}"

        for amenity in basic.get("amenities", []):
            if tag := AMENITY_MAPPING.get(amenity):
                apply_yes_no(tag, item, True)

        if facebook := clean_social_media(contact.get("facebook"), "facebook"):
            set_social_media(item, SocialMedia.FACEBOOK, facebook)
        if instagram := clean_social_media(contact.get("instagram"), "instagram"):
            set_social_media(item, SocialMedia.INSTAGRAM, instagram)
        if images := venue_data.get("images"):
            if image_url := images[0].get("small"):
                item["image"] = image_url

        self.process_sports(item, basic)
        return item

    def process_sports(self, item: Feature, basic: dict) -> None:
        sport_slugs = [s["slug"] for s in basic.get("sports", [])]
        offerings = set(basic.get("offerings", []))
        name = basic["name"]

        # Exclusive meditation venues get amenity=meditation_centre instead of a sport tag.
        # Mixed venues map meditation slugs to sport=yoga.
        if sport_slugs and all("medit" in s.lower() for s in sport_slugs):
            apply_category(Categories.MEDITATION_CENTRE, item)
            return

        sports = []
        for slug in sport_slugs:
            if "medit" in slug.lower():
                sports.append(Sport.YOGA)
            elif sport := map_sport(slug):
                sports.append(sport)
        if sports:
            add_sport(sports, item)
        apply_category(detect_category(offerings, sport_slugs, name), item)
