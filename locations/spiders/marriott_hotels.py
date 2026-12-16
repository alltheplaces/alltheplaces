from typing import AsyncIterator

from scrapy import Spider
from scrapy.http import Request

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser


# See https://www.marriott.com/marriott-brands.mi for an explanation of the world of Marriott brands.
# Of the sites below Ritz Carlton is probably the most important.
# TODO: ["Ritz-Carlton", "Q782200"] will needs its own site spider?
# TODO: ["JW Marriott Hotels", "Q1067636"] will need its own site spider?
# TODO: ["Renaissance Hotels", "Q2143252"] will need its own site spider?
# TODO: ["Gaylord Hotels", "Q3099664"] will need its own site spider? (convention centres)
# TODO: ["Protea Hotels", "Q17092570"] will need its own site spider?
# TODO: ["Edition Hotels", "Q91218404"] will need its own site spider?
# There are other ways in:
# 'https://aloft-hotels.marriott.com/locations/'
# 'https://four-points.marriott.com/hotel-directory/'
# 'https://w-hotels.marriott.com/destinations/'
# 'https://le-meridien.marriott.com/hotel-directory/'
# 'https://sheraton.marriott.com/destinations/'
# 'https://courtyard.marriott.com/destinations/'
# 'https://westin.marriott.com/hotel-locations/'
# 'https://st-regis.marriott.com/hotel-directory/'
# 'https://fairfield.marriott.com/locations/'
# Marriott serves localised hotel pages for these countries. Other countries,
# and hotels without a page in the local language, fall back to en-us.
LOCALES = {
    "AE": "ar",
    "AR": "es",
    "AT": "de",
    "BH": "ar",
    "BO": "es",
    "BR": "pt-br",
    "CL": "es",
    "CO": "es",
    "CR": "es",
    "CY": "el",
    "DE": "de",
    "DK": "da",
    "DO": "es",
    "DZ": "fr",
    "EC": "es",
    "EG": "ar",
    "ES": "es",
    "FI": "fi",
    "FR": "fr",
    "GB": "en-gb",
    "GR": "el",
    "GT": "es",
    "HN": "es",
    "ID": "id",
    "IE": "en-gb",
    "IT": "it",
    "JO": "ar",
    "JP": "ja",
    "KR": "ko",
    "KW": "ar",
    "LU": "fr",
    "MA": "fr",
    "MC": "fr",
    "MX": "es",
    "NI": "es",
    "NL": "nl",
    "NO": "no",
    "OM": "ar",
    "PA": "es",
    "PE": "es",
    "PL": "pl-pl",
    "PR": "es",
    "PT": "pt-br",
    "PY": "es",
    "QA": "ar",
    "SA": "ar",
    "SE": "sv",
    "SN": "fr",
    "SV": "es",
    "TH": "th",
    "TN": "fr",
    "TR": "tr-tr",
    "UY": "es",
    "VE": "es",
    "VN": "vi",
}


class MarriottHotelsSpider(Spider):
    name = "marriott_hotels"
    custom_settings = {"REDIRECT_ENABLED": False, "DOWNLOAD_DELAY": 2}
    drop_attributes = {"image"}

    # Continue policy of ignoring collection hotels for now.
    my_brands = {
        "MC": ["Marriott", "Q3918608"],
        "AR": ["AC Hotel", "Q5653536"],
        "AK": "ignore",  # Autograph Collection
        "AL": ["Aloft", "Q4734166"],
        "BA": ["Marriott Beach Apartments", "Q3918608"],
        "BG": ["Bulgari Hotels", "Q91602871"],
        "BR": ["Renaissance", "Q2143252"],
        "CY": ["Courtyard", "Q1053170"],
        "DE": ["Delta Hotels", "Q5254663"],
        "DS": ["Design Hotels", "Q5264274"],
        "EB": ["Edition Hotels", "Q91218404"],
        "EL": ["Element", "Q91948072"],
        "ER": ["Marriott Executive Apartments", "Q72636824"],
        "FI": ["Fairfield Inn", "Q5430314"],
        "FP": ["Four Points by Sheraton", "Q1439966"],
        "GE": ["Gaylord Hotels", "Q3099664"],
        "JW": ["JW Marriott Hotels", "Q1067636"],
        "LC": "ignore",  # Luxury Collection
        "MD": ["Le Méridien", "Q261077"],
        "MV": ["Marriott Vacation Club", "Q6772996"],
        "OX": ["Moxy", "Q70287020"],
        "PR": ["Protea Hotel", "Q17092570"],
        "RI": ["Residence Inn", "Q7315394"],
        "RZ": ["The Ritz-Carlton", "Q782200"],
        "SI": ["Sheraton", "Q634831"],
        "SH": ["SpringHill Suites", "Q7580351"],
        "TX": "ignore",  # Tribute Portfolio
        "XR": ["St. Regis", "Q30715430"],
        "TS": ["TownePlace Suites", "Q7830092"],
        "WH": ["W Hotels", "Q7958488"],
        "WI": ["Westin Hotels & Resorts", "Q1969162"],
        "XE": ["City Express", "Q109329542"],
        "XF": ["Four Points Express", "Q1439966"],
    }

    async def start(self) -> AsyncIterator[Request]:
        letters = "ABCDEFGHIJKLMNOPQRSTUVXYZ"
        # Generate all possible Marriott brand codes.
        for x in letters:
            for y in letters:
                url = "https://pacsys.marriott.com/data/marriott_properties_{}_en-US.json".format(x + y)
                yield Request(url, callback=self.parse_brand_json)

    def parse_brand_json(self, response):
        for cities in DictParser.iter_matching_keys(response.json(), "city_properties"):
            for hotel in cities:
                yield self.parse_hotel(hotel)

    def parse_hotel(self, hotel):
        brand = self.my_brands.get(hotel["brand_code"])
        if not brand:
            self.logger.error("unknown brand: %s", hotel["brand_code"])
            return None
        if brand == "ignore":
            return None
        hotel["street_address"] = hotel.pop("address")
        item = DictParser.parse(hotel)
        item["website"] = "https://www.marriott.com/{}/{}".format(
            LOCALES.get(hotel["country_code"], "en-us"), hotel["marsha_code"]
        )
        item["ref"] = hotel["marsha_code"]
        item["image"] = hotel.get("exterior_photo")
        item["brand"], item["brand_wikidata"] = brand
        item["extras"]["capacity:rooms"] = hotel.get("number_of_rooms")
        item["extras"]["fax"] = hotel.get("fax")
        if hotel.get("bookable"):
            item["extras"]["reservation"] = "yes"
        item["extras"]["description"] = hotel.get("description_main")
        if hotel.get("has_sauna"):
            item["extras"]["sauna"] = "yes"
        apply_category(Categories.HOTEL, item)
        return item
