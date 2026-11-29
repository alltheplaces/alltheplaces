import json
import re
from html import unescape
from typing import Iterable

from scrapy.http import Response
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.pipelines.address_clean_up import merge_address_lines


class OsloKommuneNOSpider(SitemapSpider):
    name = "oslo_kommune_no"
    allowed_domains = ["www.oslo.kommune.no"]
    sitemap_urls = ["https://www.oslo.kommune.no/sitemap.xml"]
    sitemap_rules = [(r"/frivillighet/moteplasser/[^/]+/$", "parse_venue")]
    item_attributes = {"operator": "Oslo kommune", "operator_wikidata": "Q5245991", "nsi_id": "N/A"}

    def parse_venue(self, response: Response) -> Iterable[Feature]:
        name = response.xpath("//h1/text()").get()
        if response.xpath('//section[contains(@class, "ods-contactbox")]'):
            yield self.parse_location(response, name)
        else:
            for href in response.xpath('//a[contains(@href, "/frivillighet/moteplasser/")]/@href').getall():
                yield response.follow(href, self.parse_subpage, cb_kwargs={"name": name})

    def parse_subpage(self, response: Response, name: str) -> Iterable[Feature]:
        if response.xpath('//section[contains(@class, "ods-contactbox")]'):
            yield self.parse_location(response, name)

    def parse_location(self, response: Response, name: str) -> Feature:
        item = Feature()
        item["ref"] = response.url.split("/moteplasser/")[1].split("/")[0]
        item["name"] = name.strip()
        item["website"] = response.url
        address_lines = [
            line.strip()
            for line in response.xpath(
                '//section[contains(@class, "ods-contactbox")]//dt[text()="Besøksadresse"]/following-sibling::dd[1]//text()'
            ).getall()
            if line.strip()
        ]
        item["street_address"] = merge_address_lines(address_lines)
        item["postcode"] = address_lines[-1].split(" ")[0]
        item["city"] = address_lines[-1].split(" ", 1)[1].title()
        item["phone"] = response.xpath(
            '//section[contains(@class, "ods-contactbox")]//a[contains(@href, "tel:")]/@href'
        ).get()
        item["email"] = response.xpath(
            '//section[contains(@class, "ods-contactbox")]//a[contains(@href, "mailto:")]/@href'
        ).get()
        if points := re.search(r':points="([^"]+)"', response.text):
            point = json.loads(unescape(points.group(1)))[0]
            item["lat"], item["lon"] = float(point["latitude"]), float(point["longitude"])
        apply_category(Categories.COMMUNITY_CENTRE, item)
        return item
