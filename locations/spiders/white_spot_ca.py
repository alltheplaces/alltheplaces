from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours, day_range
from locations.items import Feature


class WhiteSpotCASpider(SitemapSpider):
    name = "white_spot_ca"
    item_attributes = {"brand": "White Spot", "brand_wikidata": "Q7995414"}
    sitemap_urls = ["https://www.whitespot.ca/sitemaps-1-section-locations-1-sitemap.xml"]
    sitemap_rules = [(r"/location/", "parse")]

    def parse(self, response):
        item = Feature()
        item["ref"] = response.xpath('//button[contains(@class, "update-my-spot")]/@data-location-id').get()
        item["branch"] = response.xpath('normalize-space(//div[contains(@class, "location__info")]//h1)').get()
        item["addr_full"] = response.xpath(
            'normalize-space(//div[contains(@class, "location__details-card")]//address)'
        ).get()
        item["lat"] = response.xpath('//div[contains(@class, "location__map")]/@data-lat').get()
        item["lon"] = response.xpath('//div[contains(@class, "location__map")]/@data-lng').get()
        item["phone"] = response.xpath(
            '//div[contains(@class, "location__details-card")]//a[starts-with(@href, "tel:")]/text()'
        ).get()
        item["email"] = response.xpath(
            '//div[contains(@class, "location__details-card")]//a[starts-with(@href, "mailto:")]/text()'
        ).get()
        item["website"] = response.url

        oh = OpeningHours()
        for row in response.xpath('//div[contains(@class, "accordion-row__content")]/div[span]'):
            label, times = [text.strip() for text in row.xpath("./span/text()").getall()]
            days = label.split(" – ")
            days = day_range(days[0], days[-1])

            if times == "Closed":
                oh.set_closed(days)
            else:
                open_time, close_time = times.split(" – ")
                oh.add_days_range(days, open_time, close_time, time_format="%I:%M%p")

        item["opening_hours"] = oh
        apply_category(Categories.RESTAURANT, item)
        yield item
