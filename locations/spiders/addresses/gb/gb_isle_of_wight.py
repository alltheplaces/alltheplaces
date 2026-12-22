import re

from locations.spiders.addresses.gb.uprn_enhancer_spider import UprnEnhancerSpider

# https://www.whatdotheyknow.com/request/current_list_of_assigned_council
# https://www.whatdotheyknow.com/request/os_communications
# https://www.owenboswarva.com/blog/post-addr38.htm


class GbIsleOfWightSpider(UprnEnhancerSpider):
    name = "gb_isle_of_wight"
    item_attributes = {"extras": {"addr:county": "Isle Of Wight"}}

    start_urls = [
        "https://www.whatdotheyknow.com/request/os_communications/response/3617963/attach/3/Copy%20of%20iw26%206%2044136%20002.xlsx?cookie_passthrough=1"
    ]

    ref_column = "Property UPRN"
    uprn_column = "Property UPRN"
    address_columns = ["Property Address"]

    def get_regex(self) -> re.Pattern | None:
        return re.compile(
            r"^(?P<street_address>.+?)(?:, (?P<suburb>{}))?, (?P<city>{})(?:, Isle Of Wight)?$".format(
                "|".join(
                    [
                        "Alverstone",
                        "Alverstone Garden Village",
                        "Apse Heath",
                        "Arreton",
                        "Atherfield",
                        "Barton",
                        "Binfield",
                        "Binstead",
                        "Bonchurch",
                        "Bouldnor",
                        "Brading",
                        "Branstone",
                        "Brighstone",
                        "Brook",
                        "Calbourne",
                        "Camphill",
                        "Carisbrooke",
                        "Chale",
                        "Chale Green",
                        "Chillerton",
                        "Cranmore",
                        "Godshill",
                        "Gunville",
                        "Gurnard",
                        "Havenstreet",
                        "Haylands",
                        "Lake",
                        "Luccombe",
                        "Merstone",
                        "Newbridge",
                        "Newchurch",
                        "Ningwood",
                        "Niton",
                        "Niton Undercliff",
                        "Northwood",
                        "Norton",
                        "Oakfield",
                        "Parkhurst",
                        "Pondwell",
                        "Porchfield",
                        "Rookley",
                        "Sandford",
                        "Shalfleet",
                        "Shorwell",
                        "St Helens",
                        "St Lawrence",
                        "Thorley",
                        "Wellow",
                        "Whippingham",
                        "Whiteley Bank",
                        "Whitwell",
                        "Winford",
                        "Wootton Bridge",
                        "Wroxall",
                    ]
                ),
                "|".join(
                    [
                        "Bembridge",
                        "Cowes",
                        "East Cowes",
                        "Freshwater",
                        "Newport",
                        "Ryde",
                        "Sandown",
                        "Seaview",
                        "Shanklin",
                        "Totland Bay",
                        "Ventnor",
                        "Yarmouth",
                    ]
                ),
            )
        )
