import re

from scrapy.spiders import XMLFeedSpider

from locations.categories import Extras, apply_yes_no
from locations.items import Feature


class BricoOkITSpider(XMLFeedSpider):
    name = "brico_ok_it"
    item_attributes = {"brand": "Brico OK", "brand_wikidata": "Q124719999"}
    start_urls = ["https://www.bricook.it/admin/bricook-store-locator/data.php"]

    def parse_node(self, response, selector):
        item = Feature()
        item["branch"] = (
            selector.xpath("location/text()").get().removeprefix("Brico OK").strip(" -").replace(" & #39;", "&#39;")
        )
        item["addr_full"] = selector.xpath("address/text()").get()
        if match := re.fullmatch(r"(.+), ([^,]+), \(([A-Z]{2})\), (\d{5}), ITALY", item["addr_full"]):
            item["street_address"], item["city"], item["state"], item["postcode"] = match.groups()
        apply_yes_no(Extras.DELIVERY, item, selector.xpath("cat2/text()").get() == "true")
        item["lat"] = selector.xpath("latitude/text()").get()
        item["lon"] = selector.xpath("longitude/text()").get()
        item["email"] = selector.xpath("email/text()").get()
        item["ref"] = item["website"] = selector.xpath("exturl/text()").get()
        item["phone"] = selector.xpath("telephone/text()").get()
        item["image"] = selector.xpath("storeimage/text()").get()

        yield item
