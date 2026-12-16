import re

from scrapy import Spider

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours
from locations.items import Feature
from locations.pipelines.address_clean_up import merge_address_lines


class CoffeeCultureCASpider(Spider):
    name = "coffee_culture_ca"
    item_attributes = {"brand": "Coffee Culture", "brand_wikidata": "Q130545230"}
    start_urls = ["https://coffeeculturecafe.com/locations"]

    def parse(self, response, **kwargs):
        pattern = re.compile(
            r'\{id:"(?P<ref>[^"]+)",name:"(?P<name>[^"]+)",address:"(?P<address>[^"]+)",'
            r'(?:unit:"(?P<unit>[^"]+)",)?city:"(?P<city>[^"]+)",province:"(?P<state>[^"]+)",'
            r'postalCode:"(?P<postcode>[^"]+)",country:"CA",lat:(?P<lat>[\d.-]+),lng:(?P<lon>[\d.-]+),'
            r'phone:"(?P<phone>[^"]*)",email:"(?P<email>[^"]*)",hours:"[^"]*",'
            r"weeklyHours:\$R\[\d+\]=\{(?P<weekly>[^}]*)\}"
        )
        matches = list(pattern.finditer(response.text))
        for i, match in enumerate(matches):
            item = Feature()
            item["ref"] = match.group("ref")
            item["lat"] = match.group("lat")
            item["lon"] = match.group("lon")
            item["street_address"] = merge_address_lines([match.group("address"), match.group("unit")])
            item["city"] = match.group("city")
            item["state"] = match.group("state")
            item["postcode"] = match.group("postcode")
            item["phone"] = match.group("phone")
            item["email"] = match.group("email")
            if " – " in match.group("name"):
                item["branch"] = match.group("name").split(" – ", 1)[1]
            elif match.group("name") != item["city"]:
                item["branch"] = match.group("name")
            oh = OpeningHours()
            for day, hours in re.findall(r'(\w+):"([^"]+)"', match.group("weekly")):
                oh.add_range(day, *hours.split("–"), time_format=["%I:%M%p", "%I%p"])
            item["opening_hours"] = oh
            end = matches[i + 1].start() if i + 1 < len(matches) else match.end() + 500
            if place := re.search(r'placeId:"([^"]+)"', response.text[match.end() : end]):
                item["extras"]["ref:google:place_id"] = place.group(1)
            apply_category(Categories.CAFE, item)
            yield item
