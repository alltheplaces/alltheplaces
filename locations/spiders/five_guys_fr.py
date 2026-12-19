from typing import Iterable

from locations.items import Feature
from locations.spiders.five_guys_au import FiveGuysAUSpider


class FiveGuysFRSpider(FiveGuysAUSpider):
    name = "five_guys_fr"
    api_key = "8305fbf269956ad9f4ebacaa7363a875"
    experience_key = "search-backend-fr"
    locale = "fr"

    def parse_item(self, location: dict, item: Feature) -> Iterable[Feature]:
        item.pop("twitter", None)  # national brand account on every restaurant
        yield from super().parse_item(location, item)
