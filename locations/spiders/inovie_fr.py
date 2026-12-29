import json
import re

from scrapy import Request, Spider

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.hours import DAYS_FR, OpeningHours


class InovieFRSpider(Spider):
    name = "inovie_fr"
    item_attributes = {"brand": "INOVIE", "brand_wikidata": "Q106856568"}
    # The locator ajax call returns all labs with address/geo, but phone and
    # opening hours are only rendered on each lab page, so those need one
    # request per lab. A single-call variant would drop phone/opening_hours.

    links = {}
    filiales = {}

    async def start(self):
        yield Request(
            "https://inovie.fr/wp-json/wp/v2/filiale?per_page=100&_fields=name,slug",
            callback=self.parse_filiales,
        )

    def parse_filiales(self, response):
        self.filiales = {t["slug"]: t["name"] for t in json.loads(response.text)}
        yield Request(
            "https://inovie.fr/wp-json/wp/v2/laboratoire?per_page=100&page=1&_fields=id,link",
            callback=self.parse_index,
        )

    def parse_index(self, response):
        for post in json.loads(response.text):
            self.links[post["id"]] = post["link"]
        page = int(response.url.rsplit("page=", 1)[1].split("&")[0])
        if page < int(response.headers["X-WP-TotalPages"].decode()):
            yield Request(
                response.url.replace(f"page={page}&", f"page={page + 1}&"),
                callback=self.parse_index,
            )
        else:
            yield Request(
                "https://inovie.fr/wp-admin/admin-ajax.php",
                method="POST",
                headers={"Content-Type": "application/x-www-form-urlencoded"},
                body=(
                    "action=gmw_form_ajax_submission&form_submitted=&filters=&page=1&form_id=7&per_page_triggered=0"
                    "&form_values=address%5B%5D%3D%26distance%3D200%26units%3Dmetric%26post%5B%5D%3Dlaboratoire"
                    "%26page%3D1%26per_page%3D2000%26lat%3D%26lng%3D%26form%3D7%26action%3Dfs"
                ),
                callback=self.parse_locations,
            )

    def parse_locations(self, response):
        for loc in json.loads(response.text)["results"]:
            item = DictParser.parse(
                {
                    k: v
                    for k, v in {
                        "id": loc["ID"],
                        "title": loc["post_title"],
                        "lat": loc["lat"],
                        "lng": loc["lng"],
                        "street_number": loc["street_number"],
                        "street_name": loc["street_name"],
                        "city": loc["city"],
                        "postcode": loc["postcode"],
                        "country": loc["country_code"],
                    }.items()
                    if v
                }
            )
            apply_category(Categories.MEDICAL_LABORATORY, item)
            if website := self.links.get(int(loc["ID"])):
                item["website"] = website
                if filiale := self.filiales.get(website.split("/laboratoire/")[1].split("/")[0]):
                    item["operator"] = filiale
                yield Request(website, callback=self.parse_page, meta={"item": item})
            else:
                yield item

    def parse_page(self, response):
        item = response.meta["item"]
        if phone := response.css("div.contact a[href^='tel:']::attr(href)").get():
            item["phone"] = phone
        if image := response.css("section.featured-image img::attr(src)").get():
            if "image-labo-par-defaut" not in image:
                item["image"] = image
        oh = OpeningHours()
        for row in response.css("section.lab-hours li"):
            day = DAYS_FR[row.css("span.day::text").get().strip()]
            times = row.css("span.time::text").get().split("•")[-1]
            if "Fermé" in times:
                oh.set_closed(day)
            for start, end in re.findall(r"(\d{2}:\d{2})-(\d{2}:\d{2})", times):
                oh.add_range(day, start, end)
        if oh:
            item["opening_hours"] = oh
        yield item
