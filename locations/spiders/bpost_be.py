import re
from typing import AsyncIterator

from scrapy import Request
from scrapy.spiders import XMLFeedSpider

from locations.categories import Categories, apply_category
from locations.items import Feature


class BpostBESpider(XMLFeedSpider):
    name = "bpost_be"
    itertag = "Record"

    async def start(self) -> AsyncIterator[Request]:
        # The locator only answers with the points within about 25 km of a postcode
        for postcode in range(1000, 10000, 10):
            yield Request(
                f"https://pudo.bpost.be/Locator?Function=search&Partner=999999&Language=EN&Zone={postcode}&Type=7&Limit=20000"
            )

    def parse_node(self, response, selector):
        item = Feature()
        point_type = selector.xpath("Type/text()").get()
        item["ref"] = "{}-{}".format(point_type, selector.xpath("Id/text()").get())
        item["housenumber"] = selector.xpath("Number/text()").get()
        item["street"] = selector.xpath("Street/text()").get().title()
        item["postcode"] = selector.xpath("Zip/text()").get()
        item["city"] = selector.xpath("City/text()").get().title()
        item["lat"] = selector.xpath("Latitude/text()").get()
        item["lon"] = selector.xpath("Longitude/text()").get()
        name = selector.xpath("Name/text()").get().title()

        if point_type == "1":
            apply_category(Categories.POST_OFFICE, item)
            item["operator"] = "bpost"
            item["operator_wikidata"] = "Q740553"
            item["branch"] = name
        elif point_type == "2":
            apply_category(Categories.GENERIC_POI, item)
            item["name"] = name
            item["extras"]["post_office"] = "post_partner"
            item["extras"]["post_office:brand"] = "bpost"
            item["extras"]["post_office:brand:wikidata"] = "Q740553"
        elif point_type == "4":
            apply_category(Categories.PARCEL_LOCKER, item)
            item["brand"] = "bpost"
            item["brand_wikidata"] = "Q740553"
            # "BBOX 24/7 CARREFOUR DAMPOOR", "PAKJESAUTOMAAT BPOST GENT ROOIGEM"
            item["branch"] = re.sub(r"^(Bbox|Pakjesautomaat)( 24/7)?( Bpost)? ", "", name)
        else:
            return

        return item
