import re
from typing import Any, Iterable
from urllib.parse import urlparse

import chompjs
from scrapy import Request, Spider
from scrapy.http import Response

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.items import Feature
from locations.linked_data_parser import LinkedDataParser
from locations.pipelines.address_clean_up import clean_address


class BeoneESSpider(Spider):
    name = "beone_es"
    item_attributes = {"brand": "Beone", "brand_wikidata": "Q126180054"}
    start_urls = ["https://beone.es/centros-deportivos"]

    def parse(self, response: Response, **kwargs: Any) -> Any:
        pattern = re.compile(r"var marcadores = (.+);.+?var map", re.DOTALL)
        for location in chompjs.parse_js_object(
            response.xpath('//script[contains(text(),"var marcadores")]/text()').re_first(pattern)
        ):
            # Activity sub-pages of a centre (/centros-deportivos/<province>/<centre>/<activity>) carry no location
            if len(urlparse(location[7]).path.strip("/").split("/")) > 3:
                self.crawler.stats.inc_value(f"atp/{self.name}/skipped_activity_page")
                continue
            item = Feature()
            item["lat"], item["lon"], item["city"] = location[:3]
            address = location[4].replace("<br>", "").replace("Polideportivo Galztaraborda:", "")
            if "s/n" in address.lower():
                item["street"] = clean_address(address.replace("S/N", "s/n").split("s/n")[0])
            else:
                item["street_address"] = clean_address(address)
            item["phone"] = location[5].split("<br>")[0].replace("Polideportivo Galztaraborda:", "")  # sports centre
            # location[6] : phone numbers for other facilities like swimming pools etc
            item["ref"] = item["website"] = location[7]
            yield Request(location[7], callback=self.parse_centre, cb_kwargs={"item": item})

    def parse_centre(self, response: Response, item: Feature) -> Iterable[Feature]:
        if centre := LinkedDataParser.find_linked_data(response, "SportsActivityLocation"):
            item["branch"] = centre["name"].removeprefix("BeOne ")
            item["email"] = centre.get("email")
            LinkedDataParser.parse_same_as(centre, item)
        item["image"] = response.xpath('//meta[@property="og:image"]/@content').get()

        facilities = response.xpath(
            '(//ul[@class="o-instalaciones__tabs"])[1]//li/button/text()|'
            '(//ul[@class="o-instalaciones__tabs"])[1]//div[@class="tab--zonas"]//li/text()'
        ).getall()
        facilities = [f.strip().lower() for f in facilities]
        apply_yes_no(Extras.SWIMMING_POOL, item, any("piscina" in f for f in facilities))
        apply_yes_no("sauna", item, any("sauna" in f for f in facilities))

        apply_category(Categories.GYM, item)
        yield item
