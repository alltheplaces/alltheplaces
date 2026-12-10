import re
from typing import Any

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import DAYS_HU, OpeningHours
from locations.items import Feature

MAGYAR_POSTA = {"operator": "Magyar Posta", "operator_wikidata": "Q145614"}
POST_PARTNER = {
    "post_office": "post_partner",
    "post_office:brand": "Magyar Posta",
    "post_office:brand:wikidata": "Q145614",
}


class MagyarPostaHUSpider(Spider):
    name = "magyar_posta_hu"
    allowed_domains = ["httpmegosztas.posta.hu"]
    # Daily export of all service points that Magyar Posta publishes for webshops
    start_urls = ["https://httpmegosztas.posta.hu/PartnerExtra/OUT/PostInfo.xml"]

    def parse(self, response: Response, **kwargs: Any) -> Any:
        for post in response.xpath("/postInfo/post"):
            item = Feature()
            item["ref"] = post.xpath("ID/text()").get()
            name = post.xpath("name/text()").get()
            item["postcode"] = post.xpath("@zipCode").get()
            item["city"] = post.xpath("city/text()").get()
            item["street"] = " ".join(post.xpath("street/name/text() | street/type/text()").getall())
            item["housenumber"] = post.xpath("street/houseNumber/text()").get()
            item["lat"] = post.xpath("gpsData/WGSLat/text()").get().replace(",", ".")
            item["lon"] = post.xpath("gpsData/WGSLon/text()").get().replace(",", ".")

            item["opening_hours"] = OpeningHours()
            for day in post.xpath("workingHours/days"):
                for n in ("1", "2"):
                    if start := day.xpath(f"From{n}/text()").get():
                        item["opening_hours"].add_range(
                            DAYS_HU[day.xpath("day/text()").get()], start, day.xpath(f"To{n}/text()").get()
                        )

            point_type = post.xpath("ServicePointType/text()").get()
            if point_type == "CS":
                item.update({"brand": "MPL", "brand_wikidata": "Q131431491"} | MAGYAR_POSTA)
                apply_category(Categories.PARCEL_LOCKER, item)
            elif point_type == "PP":
                # PostaPont counters in MOL filling stations and Coop shops, e.g. "45254 sz. MOL töltőállomás"
                item["name"] = re.sub(r"^\d+ sz\. ", "", name)
                item["extras"].update(POST_PARTNER)
                apply_category(Categories.GENERIC_POI, item)
            elif point_type == "PM":
                item["name"] = name
                if name.lower().endswith("postapartner"):
                    item["extras"].update(POST_PARTNER)
                else:
                    item.update(MAGYAR_POSTA)
                apply_category(Categories.POST_OFFICE, item)
            else:
                continue
            yield item
