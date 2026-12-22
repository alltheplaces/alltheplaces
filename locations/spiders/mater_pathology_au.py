import json
from typing import Iterable

from scrapy import Selector, Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours
from locations.items import Feature
from locations.pipelines.address_clean_up import merge_address_lines


class MaterPathologyAUSpider(Spider):
    name = "mater_pathology_au"
    item_attributes = {"brand": "Mater Pathology", "brand_wikidata": "Q126174928", "name": "Mater Pathology"}
    start_urls = ["https://www.mater.org.au/health-services/our-services/mater-pathology/collection-centres"]

    def parse(self, response: Response) -> Iterable[Feature]:
        coordinates = {}
        for marker in json.loads(response.xpath("//@data-markers").get()):
            title = Selector(text=marker["InfoWindow"]).xpath("//strong/text()").get()
            coordinates[title] = (marker["Latitude"], marker["Longitude"])

        for centre in response.xpath("//div[@data-collection-centre]"):
            item = Feature()
            item["ref"] = centre.xpath('.//button[@class="c-collection-centres__expand-trigger"]/@aria-controls').get()
            name = centre.xpath('.//h2[@class="c-collection-centres__name"]/text()').get()
            item["branch"] = name.removeprefix("Mater Pathology ")
            item["addr_full"] = merge_address_lines(
                centre.xpath('.//p[@class="c-collection-centres__address"]/text()').getall()
            )
            item["phone"] = centre.xpath('.//a[starts-with(@href, "tel:")]/@href').get()
            item["lat"], item["lon"] = coordinates[name]
            item["opening_hours"] = OpeningHours()
            # Only the first line of each day has the hours; later lines are lunch closures.
            for day in centre.xpath('.//div[@class="c-collection-centres__opening-hours-wrapper"]'):
                item["opening_hours"].add_ranges_from_string(" ".join(day.xpath("./p[1]//text()").getall()))
            apply_category(Categories.SAMPLE_COLLECTION, item)
            yield item
