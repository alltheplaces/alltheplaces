import json
from datetime import date

from scrapy import Request
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import DAYS_DE, OpeningHours, sanitise_day
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class RentasDESpider(StructuredDataSpider):
    name = "rentas_de"
    item_attributes = {"brand": "Rentas", "brand_wikidata": "Q108602539"}
    start_urls = ["https://rentas.de/rentas-service-center-in-deutschland/"]
    wanted_types = ["HardwareStore"]
    search_for_twitter = False
    search_for_facebook = False
    drop_attributes = {"email"}

    def parse(self, response: Response, **kwargs):
        collection = json.loads(response.xpath('//script[@type="application/ld+json"]/text()').get())
        for location in collection["mainEntity"]:
            # The listed URLs all sit under /in/muenster/ and render the Münster page; the slug alone works.
            slug = location["url"].rstrip("/").rsplit("/", 1)[1]
            yield Request(f"https://rentas.de/rentas-service-center/in/{slug}/", callback=self.parse_sd)

    def post_process_item(self, item: Feature, response: Response, ld_data: dict, **kwargs):
        item["ref"] = response.url.rstrip("/").rsplit("/", 1)[1]
        item["branch"] = item.pop("name").removesuffix(" | Rentas")
        lines = ld_data["address"]["streetAddress"].splitlines()
        # A lower-case first line ("im toom Baumarkt") names the DIY store the service centre sits in.
        item["street_address"] = lines[1] if lines[0][0].islower() else lines[0]
        item["opening_hours"] = OpeningHours()
        today = date.today().isoformat()
        for rule in ld_data["openingHoursSpecification"]:
            # Some centres publish separate summer and winter hours.
            if not rule.get("validFrom", today) <= today <= rule.get("validThrough", today):
                continue
            for day in rule["dayOfWeek"]:
                item["opening_hours"].add_range(sanitise_day(day, DAYS_DE), rule["opens"], rule["closes"])
        apply_category(Categories.SHOP_TOOL_HIRE, item)
        yield item
