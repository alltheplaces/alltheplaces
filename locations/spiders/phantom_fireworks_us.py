from typing import Iterable

from scrapy.http import Response
from scrapy.spiders import SitemapSpider

from locations.hours import OpeningHours
from locations.items import Feature


class PhantomFireworksUSSpider(SitemapSpider):
    name = "phantom_fireworks_us"
    item_attributes = {"brand": "Phantom Fireworks", "brand_wikidata": "Q112895266"}
    sitemap_urls = ["https://fireworks.com/sitemap.xml"]
    sitemap_rules = [(r"/locations/[^/]+$", "parse")]

    def parse(self, response: Response) -> Iterable[Feature]:
        store = response.xpath("//main//section[contains(@class, 'lg:flex-1')]")
        address = store.xpath(".//a[contains(@href, '/maps/dir/')][1]")
        name = response.xpath("//main//h2/text()").get()
        if not name.startswith("Phantom"):
            # The same site lists Boom Boss stores
            return
        item = Feature()
        item["ref"] = item["website"] = response.url
        item["name"] = name
        item["street_address"] = address.xpath("./div/div[1]/text()").get()
        item["city"], item["state"], item["postcode"] = address.xpath(
            "./div/div[2]/span[not(text()=',')]/text()"
        ).getall()
        item["phone"] = store.xpath(".//a[starts-with(@href, 'tel:')]/@href").get()

        item["opening_hours"] = OpeningHours()
        for line in store.xpath(".//div[span[contains(@class, 'w-24')]]"):
            item["opening_hours"].add_ranges_from_string(
                " ".join(line.xpath(".//text()").getall()).replace("7 Days", "Mon-Sun")
            )
        yield item
