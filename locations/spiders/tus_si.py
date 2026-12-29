import chompjs
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.hours import DAYS_3_LETTERS, OpeningHours
from locations.items import Feature


class TusSISpider(SitemapSpider):
    name = "tus_si"
    item_attributes = {"brand": "Tuš", "brand_wikidata": "Q107183357"}
    sitemap_urls = ["https://www.tus.si/tus_shops_offices-sitemap.xml"]
    sitemap_rules = [(r"/poslovalnica/tus-", "parse")]
    # Some sitemap entries redirect to the home page
    custom_settings = {"REDIRECT_ENABLED": False}

    def parse(self, response):
        item = Feature()
        item["ref"] = item["website"] = response.url
        item["name"] = response.xpath('//div[contains(@class, "single-shop-icons-parent")]/h4/text()').get()
        item["addr_full"] = response.xpath('//p[@class="address-single-shop"]/text()').get()
        item["phone"] = response.xpath('//a[starts-with(@href, "tel:")]/@href').get()
        item["email"] = response.xpath('//a[starts-with(@href, "mailto:")]/@href').get()

        hours = chompjs.parse_js_object(response.xpath('//script[contains(text(), "var workHours")]/text()').get())
        item["opening_hours"] = OpeningHours()
        for day in DAYS_3_LETTERS:
            if hours[day.lower()] in ("", "00:00 - 00:00"):
                item["opening_hours"].set_closed(day)
            else:
                item["opening_hours"].add_range(day, *hours[day.lower()].split(" - "))

        if "/tus-cash" in response.url:
            apply_category(Categories.SHOP_WHOLESALE, item)
        else:
            apply_category(Categories.SHOP_SUPERMARKET, item)
        yield item
