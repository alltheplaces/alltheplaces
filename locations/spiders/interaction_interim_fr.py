import html
import re
from typing import Any, Iterable
from urllib.parse import urlparse

from scrapy import Selector
from scrapy.http import Request, Response

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider
from locations.pipelines.address_clean_up import merge_address_lines

PARTNER_BRANDS = ("Expert & Manager",)


class InteractionInterimFRSpider(JSONBlobSpider):
    name = "interaction_interim_fr"
    item_attributes = {"brand": "Interaction", "name": "Interaction"}
    locations_key = "features"
    start_urls = ["https://www.interaction-interim.com/agency.json"]

    def pre_process_data(self, feature: dict) -> None:
        feature.update(feature.pop("properties"))
        sel = Selector(text=feature["description"].replace("<br>", "\n"))
        feature["website"] = sel.xpath("//a/@href").get()
        feature["slug"] = urlparse(feature["website"]).path.rsplit("/", 1)[-1]
        lines = [line.strip() for line in "".join(sel.xpath("//text()").getall()).split("\n") if line.strip()]
        feature["name"] = html.unescape(lines[0])
        street_lines = []
        for line in lines[2:]:
            if "@" in line:
                feature["email"] = line
            elif sum(c.isdigit() for c in line) >= 9 and re.fullmatch(r"[+\d][\d\s().+-]*", line):
                feature["phone"] = line
            elif m := re.fullmatch(r"(\d{5})\s*-\s*(.+)", line):
                feature["postcode"], feature["city"] = m.groups()
            elif line.startswith("- "):
                feature["city"] = line[2:]
            else:
                street_lines.append(html.unescape(line))
        if street_lines:
            feature["street_address"] = merge_address_lines(street_lines)

    def post_process_item(self, item: Feature, response: Response, feature: dict, **kwargs: Any) -> Iterable[Feature]:
        apply_category(Categories.OFFICE_EMPLOYMENT_AGENCY, item)
        name = item.pop("name")
        if feature.get("email", "").endswith("@expert-manager.fr") or any(name.startswith(b) for b in PARTNER_BRANDS):
            item["brand"] = "Expert & Manager"
            item["name"] = "Expert & Manager"
            item["branch"] = re.split(r"\s+-\s+", name, maxsplit=1)[-1]
        else:
            item["branch"] = re.sub(r"^(Interaction|Inside)\b[^\n]*?\s+-\s+", "", name) or name
        yield Request(feature["website"], callback=self.parse_hours, cb_kwargs={"item": item})

    def parse_hours(self, response: Response, item: Feature) -> Iterable[Feature]:
        oh = OpeningHours()
        for rule in response.xpath("//meta[@itemprop='openingHours']/@content").getall():
            oh.add_ranges_from_string(rule)
        if oh.day_hours:
            item["opening_hours"] = oh
        yield item
