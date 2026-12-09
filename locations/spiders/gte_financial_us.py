from scrapy.spiders import SitemapSpider

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.google_url import extract_google_position
from locations.hours import OpeningHours
from locations.items import Feature
from locations.pipelines.address_clean_up import merge_address_lines


class GteFinancialUSSpider(SitemapSpider):
    name = "gte_financial_us"
    item_attributes = {"brand": "GTE Financial", "brand_wikidata": "Q5514676"}
    sitemap_urls = ["https://www.gtefinancial.org/sitemap.xml"]
    sitemap_rules = [(r"\.org/about/overview/locations-and-atms/[^/]+$", "parse")]

    def parse(self, response):
        item = Feature()
        item["ref"] = item["website"] = response.url
        item["branch"] = response.xpath("//h1/text()").get()
        address = response.xpath('//h3[text()="Address"]/following::div[@class="cmp-text"][1]')
        item["addr_full"] = merge_address_lines(address.xpath(".//text()").getall())
        extract_google_position(item, address)
        item["phone"] = response.xpath(
            'normalize-space(//h3[text()="Phone"]/following::div[@class="cmp-text"][1]/p)'
        ).get()

        hours = response.xpath('//h3[text()="Hours"]/following::div[@class="cmp-text"][1]/p[1]//text()').getall()
        if hours[0].strip() == "Lobby":
            item["opening_hours"] = OpeningHours()
            # "M-F: 9AM-5PM", which the parser does not read as a day range
            item["opening_hours"].add_ranges_from_string(" ".join(hours[1:]).replace("M-F", "Mon-Fri"))
            apply_category(Categories.BANK, item)
            apply_yes_no(Extras.ATM, item, True)
        else:
            # Hyde Park has only a virtual teller lobby and an ATM
            apply_category(Categories.ATM, item)
        yield item
