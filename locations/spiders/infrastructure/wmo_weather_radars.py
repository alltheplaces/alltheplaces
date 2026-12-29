from typing import Iterable

from scrapy import Spider
from scrapy.http import FormRequest, Response

from locations.categories import Categories, MonitoringTypes, apply_category, apply_yes_no
from locations.items import Feature


class WmoWeatherRadarsSpider(Spider):
    name = "wmo_weather_radars"
    # Service hosted for the WMO by the Turkish State Meteorological Service (Q7855314)
    allowed_domains = ["wrd.mgm.gov.tr"]
    start_urls = ["https://wrd.mgm.gov.tr/Radar/List"]

    def parse(self, response: Response, start: int = 0, csrf: str | None = None) -> Iterable[FormRequest]:
        csrf = csrf or response.xpath('//meta[@name="csrf-hash"]/@content').get()
        # The search endpoint returns at most 100 radars per request
        yield FormRequest(
            url="https://wrd.mgm.gov.tr/Radar/Search",
            formdata={"start": str(start), "length": "100", "csrf_test_name": csrf},
            callback=self.parse_radars,
            cb_kwargs={"start": start, "csrf": csrf},
        )

    def parse_radars(self, response: Response, start: int, csrf: str) -> Iterable[Feature | FormRequest]:
        data = response.json()
        if start + 100 < data["recordsTotal"]:
            yield from self.parse(response, start + 100, csrf)
        for radar in data["data"]:
            if not radar["RADAR_LAT"] or not radar["RADAR_LON"]:
                # A small number of radars supplied without coordinates are mostly
                # blank records and of very little to no use. Ignore these few
                # radars to avoid errors relating to missing data.
                continue
            properties = {
                "ref": radar["WSI"],
                "name": radar["RADAR_NAME"],
                "lat": radar["RADAR_LAT"],
                "lon": radar["RADAR_LON"],
                # If no operator is listed, use the owner field instead.
                "operator": radar["AUTHORITY_NAME"] or radar["OWNER_NAME"],
                "country": radar["ALPHA2"],
            }
            apply_category(Categories.MONITORING_STATION, properties)
            apply_category(Categories.ANTENNA, properties)
            properties["extras"]["tower:type"] = "radar"
            properties["extras"]["tower:construction"] = "dome"
            apply_yes_no(MonitoringTypes.WEATHER, properties, True)
            properties["extras"]["ref:wigos"] = properties["ref"]
            if radar["ELEVATION"] and (elevation_m := round(float(radar["ELEVATION"]))) > 0:
                properties["extras"]["ele"] = f"{elevation_m}"
            if radar["TOWER_HEIGHT"] and (height_m := round(float(radar["TOWER_HEIGHT"]))) > 0:
                properties["extras"]["height"] = f"{height_m}"
            if radar["MANUFACTURER_NAME"]:
                properties["extras"]["manufacturer"] = radar["MANUFACTURER_NAME"]
            if radar["FREQUENCY"] and (frequency_mhz := round(float(radar["FREQUENCY"]))) > 0:
                properties["extras"]["frequency"] = f"{frequency_mhz * 1000000}"
            if radar["PEAK_POWER"] and (power_kw := round(float(radar["PEAK_POWER"]))) > 0:
                properties["extras"]["rating"] = f"{power_kw} kW"
            match radar["POLARIZATION"]:
                case "D":
                    properties["extras"]["antenna:polarisation"] = "dual"
                case "S":
                    properties["extras"]["antenna:polarisation"] = "single"
                case None | "":
                    pass
                case polarisation:
                    self.logger.warning(
                        "Unknown antenna polarisation '{}' for radar with WIGOS ID {}".format(
                            polarisation, properties["ref"]
                        )
                    )
            if radar["INSTALL_DATE"]:
                properties["extras"]["start_date"] = radar["INSTALL_DATE"]
            yield Feature(**properties)
