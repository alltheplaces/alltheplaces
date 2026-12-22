import json
import re
from typing import Any

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import DAYS, DAYS_DE, OpeningHours, day_range, sanitise_day
from locations.items import Feature


def key(text: str) -> str:
    text = text.lower().replace("ß", "ss").replace("ä", "ae").replace("ö", "oe").replace("ü", "ue")
    return re.sub(r"[^a-z0-9]", "", text)


class ArmbrusterDESpider(Spider):
    name = "armbruster_de"
    item_attributes = {"brand": "Armbruster", "brand_wikidata": "Q67987954"}
    allowed_domains = ["www.armbruster-baeckerei.de"]
    start_urls = ["https://www.armbruster-baeckerei.de/standorte/"]

    def parse(self, response: Response, **kwargs: Any) -> Any:
        markers = []
        for match in re.finditer(r"var Location_Marker_(\d+) = \[([\d.]+), ([\d.]+)\];", response.text):
            popup = re.search(r'popupContent: "(.*?)"\n', response.text[match.start() : match.start() + 1200], re.S)
            popup_text = json.loads(f'"{popup.group(1)}"')
            host = re.search(r'h4 d-block">(.*?)</span>', popup_text).group(1)
            address = re.search(r"<p>(.*?)</p>", popup_text).group(1)
            markers.append(
                {
                    "ref": match.group(1),
                    "lon": match.group(2),
                    "lat": match.group(3),
                    "host": host,
                    "address_key": key(address),
                }
            )

        for store in response.xpath(
            "//div[contains(@class, 'filter__content') and contains(@class, 'd-none')]"
            "//div[contains(@class, 'filter__item')]"
        ):
            item = Feature()
            header = store.xpath(".//div[contains(@class, 'filterable__content')]")
            city_postcode = header.xpath(".//span[@href]/text()").get()
            item["city"], item["postcode"] = re.match(r"(.*\S)\s*\((\d{5})\)", city_postcode).groups()
            item["branch"] = header.xpath(".//p[2]/text()").get()
            item["street_address"] = header.xpath(".//p[3]/text()").get()
            item["phone"] = store.xpath(".//a[starts-with(@href, 'tel:')]/text()").get()
            item["website"] = response.urljoin(store.xpath(".//span[@href]/@href").get())

            candidates = [m for m in markers if m["address_key"].startswith(key(item["street_address"]))]
            marker = (
                candidates[0]
                if len(candidates) == 1
                else next(m for m in candidates if key(m["host"]) == key(item["branch"]))
            )
            markers.remove(marker)
            item["ref"] = marker["ref"]
            item["lat"] = marker["lat"]
            item["lon"] = marker["lon"]

            oh = OpeningHours()
            columns = [day_range(DAYS[0], DAYS[4]), [DAYS[5]], [DAYS[6]]]
            for days, cell in zip(columns, store.xpath(".//p[@class='font-18']")):
                text = " ".join("".join(cell.xpath(".//text()").getall()).split())
                if "geschlossen" in text:
                    oh.set_closed(days)
                elif "/" in text:
                    for part in text.split("/"):
                        day_spec = re.split(r"\d", part, maxsplit=1)[0].strip()
                        if " - " in day_spec:
                            start, end = day_spec.split(" - ")
                            part_days = day_range(sanitise_day(start, DAYS_DE), sanitise_day(end, DAYS_DE))
                        elif " und " in day_spec:
                            part_days = [sanitise_day(day, DAYS_DE) for day in day_spec.split(" und ")]
                        else:
                            part_days = [sanitise_day(day_spec, DAYS_DE)]
                        times = re.findall(r"(\d{1,2}\.\d{2})", part)
                        oh.add_days_range(part_days, times[0], times[1], time_format="%H.%M")
                else:
                    times = re.findall(r"(\d{1,2}\.\d{2})", text)
                    oh.add_days_range(days, times[0], times[1], time_format="%H.%M")
            item["opening_hours"] = oh

            apply_category(Categories.SHOP_BAKERY, item)

            yield item
