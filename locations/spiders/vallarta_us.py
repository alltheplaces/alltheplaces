from scrapy.spiders import SitemapSpider

from locations.hours import DAYS, OpeningHours
from locations.items import Feature, set_planned


class VallartaUSSpider(SitemapSpider):
    name = "vallarta_us"
    item_attributes = {"brand": "Vallarta", "brand_wikidata": "Q7911833"}
    allowed_domains = ["vallartasupermarkets.com"]
    sitemap_urls = ("https://vallartasupermarkets.com/store-sitemap.xml",)
    sitemap_rules = [(r"https://vallartasupermarkets.com/store-locations/[\w-]+/", "parse_store")]

    def parse_store(self, response):
        # No lat/lon in source code; Google map link contains address
        item = Feature()
        address = response.xpath("//div[@class='blade store-location']/div/div/div[2]/p[1]/text()").getall()

        item["ref"] = item["website"] = response.url
        item["name"] = response.xpath("//div[@class='page-breadcrumb']/span/text()").get()
        item["street_address"] = address[1].strip()
        item["city"] = address[2].split(",")[0].strip()
        item["state"] = address[2].split(" ")[-2].strip()
        item["postcode"] = address[2].split(" ")[-1].strip()
        if phone := response.xpath("//a[@class='tel']/text()").get():
            item["phone"] = phone.strip()
        if response.xpath("//div[@class='hours-open']//span[contains(text(), 'Coming Soon')]"):
            set_planned(item)
        try:
            if days := response.xpath("//div[contains(@class, 'days')]/text()").get():
                if hours := response.xpath("//div[contains(@class, 'hours')]//p/text()").get():
                    item["opening_hours"] = self.parse_hours(days.strip(), hours.strip())
        except Exception as e:
            self.logger.error(f"Failed to parse hours for {item['name']}, {e}")
        yield item

    def parse_hours(self, days, hours):
        opening_hours = OpeningHours()

        # "7 Days a Week" or "7 días a la semana"
        if days.startswith("7 "):
            open_time, close_time = hours.replace(" ", "").split("-")

            for day in DAYS:
                opening_hours.add_range(
                    day=day,
                    open_time=open_time,
                    close_time=close_time,
                    time_format="%I:%M%p",
                )
        else:
            return None

        return opening_hours
