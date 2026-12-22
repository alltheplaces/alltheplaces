import json
import re
from typing import Any, Iterable

from scrapy import Request
from scrapy.http import Response

from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class BritHotelFRSpider(StructuredDataSpider):
    name = "brit_hotel_fr"
    item_attributes = {"brand": "Brit Hotel", "brand_wikidata": "Q2925673"}
    start_urls = ["https://www.brithotel.fr/hotels"]
    wanted_types = ["Hotel"]
    search_for_twitter = False
    search_for_facebook = False

    def parse(self, response: Response, **kwargs: Any) -> Iterable[Request]:
        data = json.loads(response.xpath("//@data-initial-results").get())
        for hotel in data["markers"]:
            if not hotel["minisite_url"]:
                continue
            yield Request(hotel["minisite_url"], callback=self.parse_sd, meta={"ref": hotel["public_id"]})

    def post_process_item(self, item: Feature, response: Response, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item["ref"] = response.meta["ref"]
        # Names look like "Brit Hotel Confort Calais" or "Brit Hotel & Spa Colmar East"
        item["branch"] = re.sub(
            r"^Brit\s+(Hotel\s+)?(&\s*(Spa|restaurant)\s+)?((Confort|Essentiel|Privilège)\s+)?",
            "",
            item.pop("name"),
            flags=re.IGNORECASE,
        )
        yield item
