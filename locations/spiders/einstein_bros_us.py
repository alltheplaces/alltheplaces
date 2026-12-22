import re

from scrapy.http import Response
from scrapy.spiders import SitemapSpider

from locations.categories import Extras, apply_yes_no
from locations.items import Feature, set_closed, set_planned, set_temporarily_closed
from locations.structured_data_spider import StructuredDataSpider


class EinsteinBrosUSSpider(SitemapSpider, StructuredDataSpider):
    name = "einstein_bros_us"
    item_attributes = {"brand": "Einstein Bros. Bagels", "brand_wikidata": "Q5349788"}
    allowed_domains = ["einsteinbros.com"]
    sitemap_urls = ["https://locations.einsteinbros.com/sitemap.xml"]
    sitemap_rules = [(r"/us/[a-z]{2}/[-\w]+/[-\w]+$", "parse_sd")]
    coordinates_pattern = re.compile(r"%7B%22latitude%22%3A([-.\d]+)%2C%22longitude%22%3A([-.\d]+)%7D")
    drop_attributes = {"image"}

    def post_process_item(self, item: Feature, response: Response, ld_data: dict, **kwargs):
        if coordinates := re.search(self.coordinates_pattern, response.text):
            item["lat"], item["lon"] = coordinates.groups()
        branch = item.pop("name").removeprefix("Einstein Bros. Bagels ")
        if branch.startswith("- CLOSED "):
            branch = branch.removeprefix("- CLOSED ")
            set_closed(item)
        elif branch.startswith("Temporarily Closed - "):
            branch = branch.removeprefix("Temporarily Closed - ")
            set_temporarily_closed(item)
        elif branch.startswith("**Coming Soon!** "):
            branch = branch.removeprefix("**Coming Soon!** ")
            set_planned(item)
        item["branch"] = branch
        yield item

    def extract_amenity_features(self, item, response: Response, ld_item):
        features = [feature["name"] for feature in ld_item.get("amenityFeature") or []]
        apply_yes_no(Extras.WIFI, item, "WiFi" in features)
        apply_yes_no(Extras.INDOOR_SEATING, item, "Dine-In" in features)
        if "Takeout Only" in features:
            item["extras"]["takeaway"] = "only"
