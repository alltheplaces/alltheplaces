from csv import DictReader
from io import StringIO
from typing import AsyncIterator, Iterable

from scrapy import Request, Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.items import Feature


class TokyoTreesJPSpider(Spider):
    name = "tokyo_trees_jp"
    item_attributes = {
        "operator": "Tokyo Metropolitan Government",
        "operator_wikidata": "Q1074185",
        "nsi_id": "N/A",
        "state": "東京都",
    }
    dataset_attributes = {
        "license": "Creative Commons Attribution 4.0 International",
        "license:website": "https://creativecommons.org/licenses/by/4.0/",
        "license:wikidata": "Q20007257",
        "attribution": "required",
        "attribution:name": "Tokyo Metropolitan Government Bureau of Construction",
    }
    allowed_domains = ["www.opendata.metro.tokyo.lg.jp"]
    no_refs = True  # Neither CSV has a per-tree identifier; the ward file's 整理番号 is a route number.
    custom_settings = {"DOWNLOAD_TIMEOUT": 300}

    async def start(self) -> AsyncIterator[Request]:
        yield Request("https://www.opendata.metro.tokyo.lg.jp/kensetsu/tokyo_gairoju.csv", callback=self.parse_ward)
        yield Request(
            "https://www.opendata.metro.tokyo.lg.jp/kensetsu/tokyo_tama_gairoju.csv", callback=self.parse_tama
        )

    def parse_ward(self, response: Response) -> Iterable[Feature]:
        for row in DictReader(StringIO(response.body.decode("cp932"))):
            yield self.parse_tree(
                species=row["樹種"],
                height=row["樹高(m)"],
                crown=row["枝張(m)"],
                trunk=row["幹周(cm）"],
                street=row["通称道路名"] or row["路線名"],
                city=row["行政区"],
                lon=row["経度"],
                lat=row["緯度"],
            )

    def parse_tama(self, response: Response) -> Iterable[Feature]:
        for row in DictReader(StringIO(response.body.decode("utf-8-sig"))):
            # A few rows repeat the latitude in the longitude column
            if row["longitude"].startswith("35."):
                row["longitude"] = row["latitude"] = None
            yield self.parse_tree(
                species=row["name"],
                height=row["height"],
                crown=row["width"],
                trunk=row["perimeter"],
                street=row["route_nickname"] or row["route_name"],
                city=None,
                lon=row["longitude"],
                lat=row["latitude"],
            )

    @staticmethod
    def parse_tree(
        species: str, height: str, crown: str, trunk: str, street: str, city: str, lon: str, lat: str
    ) -> Feature:
        item = Feature(lat=lat, lon=lon, street=street, city=city)
        apply_category(Categories.NATURAL_TREE, item)
        if species != "不明":
            item["extras"]["taxon:ja"] = species
        if height and height != "0":
            item["extras"]["height"] = f"{height} m"
        if crown and crown != "0":
            item["extras"]["diameter_crown"] = f"{crown} m"
        if trunk and trunk != "0":
            item["extras"]["circumference"] = f"{trunk} cm"
        return item
