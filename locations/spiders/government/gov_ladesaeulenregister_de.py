import csv
import io
from datetime import datetime
from typing import Any, Iterable

from scrapy import Request, Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.licenses import Licenses

SOCKETS = {
    "AC Typ 2 Steckdose": "type2",
    "AC Typ 2 Fahrzeugkupplung": "type2_cable",
    "DC Fahrzeugkupplung Typ Combo 2 (CCS)": "type2_combo",
    "DC CHAdeMO": "chademo",
    "AC Schuko": "schuko",
    "AC Typ 1 Steckdose": "type1",
}


class GovLadesaeulenregisterDESpider(Spider):
    name = "gov_ladesaeulenregister_de"
    dataset_attributes = Licenses.CCBY4.value | {"attribution:name": "Bundesnetzagentur.de"}
    start_urls = [
        "https://www.bundesnetzagentur.de/DE/Fachthemen/ElektrizitaetundGas/E-Mobilitaet/Ladesaeulenkarte/start.html"
    ]
    custom_settings = {"DOWNLOAD_TIMEOUT": 300, "METAREFRESH_ENABLED": False}

    def parse(self, response: Response, **kwargs: Any) -> Iterable[Request]:
        # The file name carries the date of the last update.
        yield response.follow(response.xpath('//a[contains(@href, ".csv")]/@href').get(), callback=self.parse_csv)

    def parse_csv(self, response: Response) -> Iterable[Feature]:
        text = response.body.decode("latin-1")
        for row in csv.DictReader(io.StringIO(text[text.index("Ladeeinrichtungs-ID") :]), delimiter=";"):
            item = Feature(
                ref=row["Ladeeinrichtungs-ID"],
                lat=row["Breitengrad"].replace(",", "."),
                lon=row["Längengrad"].replace(",", "."),
                operator=row["Betreiber"],
                street=row["Straße"],
                housenumber=row["Hausnummer"],
                postcode=row["Postleitzahl"],
                city=row["Ort"],
                state=row["Bundesland"],
            )
            # "0" is used when the site has no house number.
            if item["housenumber"] == "0":
                del item["housenumber"]
            apply_category(Categories.CHARGING_STATION, item)
            item["extras"]["capacity"] = row["Anzahl Ladepunkte"]
            item["extras"]["start_date"] = datetime.strptime(row["Inbetriebnahmedatum"], "%d.%m.%Y").date().isoformat()
            if row["Öffnungszeiten"] == "247":
                item["opening_hours"] = "24/7"
            if row["Informationen zum Parkraum"] == "Nur für Kunden/Besucher":
                item["extras"]["access"] = "customers"

            sockets = {}
            for point in range(1, 7):
                plugs = row[f"Steckertypen{point}"].split(";")
                outputs = row[f"Nennleistung Stecker{point}"].split(";")
                for plug, output in zip(plugs, outputs):
                    if socket := SOCKETS.get(plug.strip()):
                        count, max_output = sockets.get(socket, (0, 0.0))
                        sockets[socket] = (count + 1, max(max_output, float(output.replace(",", ".") or 0)))
            for socket, (count, output) in sockets.items():
                item["extras"][f"socket:{socket}"] = str(count)
                if output:
                    item["extras"][f"socket:{socket}:output"] = f"{output:g} kW"
            yield item
