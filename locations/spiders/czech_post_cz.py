import csv
import io
import re
import zipfile
from typing import Any, AsyncIterator

from scrapy import Request, Spider
from scrapy.http import JsonRequest, Response

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.dict_parser import DictParser
from locations.hours import DAYS_CZ, OpeningHours, sanitise_day
from locations.user_agents import BROWSER_DEFAULT

CZECH_POST = {"operator": "Česká pošta, s.p.", "operator_wikidata": "Q341090"}
CZECH_POST_PARTNER = {"post_office:brand": "Česká pošta", "post_office:brand:wikidata": "Q341090"}
PARTNER_BOX_BRANDS = {
    "z-?box": {"brand": "Z-Box", "brand_wikidata": "Q121537464"},
    "alzabox": {"brand": "AlzaBox", "brand_wikidata": "Q115254158"},
    "ox point": {"brand": "OX Point", "brand_wikidata": "Q116894862"},
    "penguin box": {"brand": "Penguin Box", "brand_wikidata": "Q120022128"},
}


class CzechPostCZSpider(Spider):
    name = "czech_post_cz"
    start_urls = ["https://www.postaonline.cz/en/vyhledat-pobocku"]
    outlets = {}
    custom_settings = {"USER_AGENT": BROWSER_DEFAULT}

    async def start(self) -> AsyncIterator[Request]:
        yield Request("https://www.ceskaposta.cz/ke-stazeni/zakaznicke-vystupy", callback=self.parse_downloads)

    def parse_downloads(self, response: Response, **kwargs: Any) -> Any:
        # Address, phone and opening hours are only in the monthly CSV exports, one for post offices and one for the rest
        csv_urls = [
            response.urljoin(response.xpath(f'//a[contains(@href, "/{name}")]/@href').get())
            for name in ("zv_posty_", "csv_provozovny-zip")
        ]
        yield Request(csv_urls[0], callback=self.parse_csv, cb_kwargs={"next_urls": csv_urls[1:]})

    def parse_csv(self, response: Response, next_urls: list[str]) -> Any:
        with zipfile.ZipFile(io.BytesIO(response.body)) as csv_zip:
            lines = csv_zip.read(csv_zip.namelist()[0]).decode("cp1250").splitlines()[1:]
        for row in csv.DictReader(lines, delimiter=";"):
            self.outlets[row["PSC"]] = row
        if next_urls:
            yield Request(next_urls[0], callback=self.parse_csv, cb_kwargs={"next_urls": next_urls[1:]})
        else:
            yield Request(self.start_urls[0])

    def parse(self, response: Response, **kwargs: Any) -> Any:
        yield JsonRequest(
            url="https://www.postaonline.cz/en/vyhledat-pobocku?p_p_id=findpostoffice_WAR_findpostportlet&p_p_lifecycle=2&p_p_resource_id=preparePostForMap",
            callback=self.parse_locations,
        )

    def parse_locations(self, response: Response, **kwargs: Any) -> Any:
        for location in response.json():
            item = DictParser.parse(location)

            if outlet := self.outlets.get(item["postcode"]):
                item["street"] = outlet["NAZ_ULICE"]
                item["housenumber"] = "/".join(
                    n for n in (outlet["CISLO_POP"], outlet["CISLO_OR"]) if n not in ("", "0")
                )
                item["city"] = outlet["OBEC"]
                # 218 218 218 is the Balíkovna customer line
                if outlet["KONT_TEL"] != "218218218":
                    item["phone"] = outlet["KONT_TEL"]
                item["opening_hours"] = OpeningHours()
                for key, open_time in outlet.items():
                    if key[2:5] == "_OD":
                        item["opening_hours"].add_range(
                            sanitise_day(key[:2], DAYS_CZ), open_time, outlet[key.replace("_OD", "_DO")]
                        )

            item["website"] = item["extras"]["website:cs"] = (
                "https://www.postaonline.cz/detail-pobocky/-/pobocky/detail/{}".format(item["postcode"])
            )
            item["extras"]["website:en"] = "https://www.postaonline.cz/en/detail-pobocky/-/pobocky/detail/{}".format(
                item["postcode"]
            )

            if location["type"] == "Balíkovna":
                apply_category(Categories.GENERIC_POI, item)
                apply_yes_no("post_office=post_partner", item, True)
                apply_yes_no(Extras.PARCEL_PICKUP, item, True)
                item["extras"].update(CZECH_POST_PARTNER)
            elif location["type"] == "Depot":
                item.update(CZECH_POST)
                apply_category(Categories.POST_DEPOT, item)
            elif location["type"] == "Post office":
                item.update(CZECH_POST)
                apply_category(Categories.POST_OFFICE, item)
            elif location["type"] in ("Postal agency", "Service point"):  # "vydejniMisto"
                apply_category(Categories.GENERIC_POI, item)
                apply_yes_no("post_office=post_partner", item, True)
                item["extras"].update(CZECH_POST_PARTNER)
            elif location["type"] == "Technical outlet":  # "technickaProvozovna"
                # Česká pošta's own back offices, of which only the delivery offices and depots are mapped
                if not re.search(r"dodejna|dist\. dod\.|^Depo |^provoz ", item["name"]):
                    continue
                item.update(CZECH_POST)
                apply_category(Categories.POST_DEPOT, item)
            elif location["type"] == "post.type.external.partner-box":  # "balikovna_box"
                apply_category(Categories.PARCEL_LOCKER, item)
                apply_yes_no("post_office=post_partner", item, True)
                for pattern, brand in PARTNER_BOX_BRANDS.items():
                    if re.search(pattern, item["name"], re.IGNORECASE):
                        item.update(brand)
                        break
            else:
                self.logger.error("Unexpected type: {}".format(location["type"]))

            yield item
