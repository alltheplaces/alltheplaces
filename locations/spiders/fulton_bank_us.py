from scrapy.spiders import SitemapSpider

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.hours import DAYS_FULL, OpeningHours
from locations.structured_data_spider import StructuredDataSpider


class FultonBankUSSpider(SitemapSpider, StructuredDataSpider):
    name = "fulton_bank_us"
    item_attributes = {"brand": "Fulton Bank", "brand_wikidata": "Q16976594"}
    sitemap_urls = ["https://www.fultonbank.com/sitemap.xml"]
    sitemap_rules = [(r"(?i)/maps-and-locations/[^/]+/?$", "parse")]
    wanted_types = ["BankOrCreditUnion", "AutomatedTeller"]
    search_for_facebook = False

    def post_process_item(self, item, response, ld_data):
        item["branch"] = item.pop("name")
        if ld_data["@type"] == "AutomatedTeller":
            apply_category(Categories.ATM, item)
        else:
            apply_category(Categories.BANK, item)
            services = response.xpath('//ul[contains(@class, "location_detail_amenities")]/li/text()').getall()
            apply_yes_no(Extras.ATM, item, "Has ATM" in services)
            apply_yes_no(Extras.CASH_IN, item, "ATM Accepts Deposits" in services)
            apply_yes_no(Extras.DRIVE_THROUGH, item, "Drive-Thru" in services)

            if hours := response.xpath(
                '//div[contains(@class, "location_detail_hourset")][h3[normalize-space()="Lobby"]]/dl/div'
            ):
                oh = OpeningHours()
                for rule in hours:
                    days = rule.xpath("./dt/text()").get().title().split(" - ")
                    start = DAYS_FULL.index(days[0])
                    end = DAYS_FULL.index(days[-1]) + 1
                    if times := rule.xpath("./dd/time/@datetime").getall():
                        oh.add_days_range(DAYS_FULL[start:end], *times)
                    elif rule.xpath('./dd/span[normalize-space()="Closed"]'):
                        oh.set_closed(DAYS_FULL[start:end])
                item["opening_hours"] = oh
        yield item
