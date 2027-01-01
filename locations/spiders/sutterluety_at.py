from scrapy import Spider

from locations.categories import Categories, apply_category
from locations.google_url import extract_google_position
from locations.hours import CLOSED_AT, DAYS_AT, OpeningHours
from locations.items import Feature
from locations.pipelines.address_clean_up import merge_address_lines


class SutterluetyATSpider(Spider):
    name = "sutterluety_at"
    item_attributes = {"brand": "Sutterlüty", "brand_wikidata": "Q1421502", "name": "Sutterlüty"}
    start_urls = ["https://www.sutterluety.at/maerkte/"]

    def parse(self, response):
        for store in response.css("article.store-locator__item"):
            item = Feature()
            item["ref"] = store.css(".locate-map::attr(data-post)").get()
            item["branch"] = store.css("h3::text").get()
            item["website"] = store.css(".store-locator__item__links a::attr(href)").get()
            extract_google_position(item, store)

            details = store.css(".store-locator__item__description > :not(.store-locator__item__description__link)")
            address, _, phone = "\n".join(details.xpath("string(.)").getall()).partition("Tel.:")
            street, _, locality = address.strip().rpartition("\n")
            postcode, _, city = locality.partition(" ")
            if street and postcode.isdigit() and city:
                item["street_address"] = merge_address_lines(street.splitlines())
                item["postcode"], item["city"] = postcode, city
            else:
                item["addr_full"] = address
            if phone:
                item["phone"] = phone.replace("/", "")

            item["opening_hours"] = OpeningHours()
            hours = store.css(".store-locator__item__opening-hours")
            for line in hours.xpath(".//p[contains(., 'Mo')]//text()").getall():
                # Starred ranges include restaurant-only hours.
                if "Gusto" not in line and "*" not in line:
                    item["opening_hours"].add_ranges_from_string(line, days=DAYS_AT, closed=CLOSED_AT)

            apply_category(Categories.SHOP_SUPERMARKET, item)
            yield item
