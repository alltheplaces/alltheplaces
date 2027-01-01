from scrapy import Spider

from locations.categories import Categories, apply_category
from locations.hours import DAYS, OpeningHours
from locations.items import Feature


class SasAmSpider(Spider):
    name = "sas_am"
    item_attributes = {"brand": "ՍԱՍ", "brand_wikidata": "Q118347380", "name": "ՍԱՍ"}
    start_urls = ["https://www.sas.am/about/our-supermarkets/"]

    def parse(self, response):
        for point in response.css(".js-map-point"):
            item = Feature()
            item["ref"] = point.attrib["data-point-id"]
            item["lat"] = point.attrib["data-lat"]
            item["lon"] = point.attrib["data-lon"]
            item["street_address"] = point.css(".js-map-address span::text").get()
            if image := point.css(".shops__point-banner-img::attr(src)").get():
                item["image"] = response.urljoin(image)

            hours = point.css("div.shops__point-list-item span::text").get()
            oh = OpeningHours()
            if hours == "24/7":
                oh.add_days_range(DAYS, "00:00", "23:59")
            else:
                oh.add_ranges_from_string(f"Mo-Su {hours}")
            item["opening_hours"] = oh

            apply_category(Categories.SHOP_SUPERMARKET, item)
            yield item
