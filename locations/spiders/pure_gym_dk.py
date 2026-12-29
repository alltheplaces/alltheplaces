from typing import Any

from scrapy.http import Response

from locations.structured_data_spider import StructuredDataSpider


class PureGymDKSpider(StructuredDataSpider):
    name = "pure_gym_dk"
    name_is_branch = True
    item_attributes = {"brand": "PureGym", "brand_wikidata": "Q12311466"}
    start_urls = ["https://www.puregym.dk/find-center"]
    wanted_types = ["ExerciseGym"]

    def parse(self, response: Response, **kwargs: Any) -> Any:
        for url in response.xpath('//a/@href[starts-with(., "/find-center/")]').getall():
            yield response.follow(url, callback=self.parse_sd)
