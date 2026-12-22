import re

import chompjs
from scrapy import Spider
from w3lib.url import safe_url_string

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.pipelines.address_clean_up import merge_address_lines


class AreasFrPmSpider(Spider):
    name = "areas_fr_pm"
    item_attributes = {"brand": "Aréas Assurances", "brand_wikidata": "Q126901086"}
    start_urls = ["https://www.areas.fr/trouver-une-agence"]

    def parse(self, response):
        js_data = response.xpath('//script[contains(text(), "listeAgents")]/text()').get()
        agents_match = re.search(r"listeAgents = (\{.*?\});", js_data, re.DOTALL)
        for agent in chompjs.parse_js_object(agents_match.group(1)).values():
            if agent["txtFerme"]:
                # Closed agency (pending a new agent): the site shows the head
                # office's postal address instead. "ferme" misses some of them.
                continue
            item = Feature(
                ref=agent["i"],
                lat=agent["lat"] if agent["lat"] != "0" else None,
                lon=agent["lng"] if agent["lng"] != "0" else None,
                street_address=merge_address_lines([agent["adr1"], agent["adr2"]]),
                postcode=agent["cp"].zfill(5),
                city=agent["v"].strip(),
                phone=agent["t"] or None,
                website=safe_url_string("https://www.areas.fr" + agent["l"]),
            )
            apply_category(Categories.OFFICE_INSURANCE, item)
            # No opening_hours: the hours widget on agency pages shows a rolling
            # window starting today and today's row only carries an open/closed
            # status, so a full week is never available on a single page.
            yield item
