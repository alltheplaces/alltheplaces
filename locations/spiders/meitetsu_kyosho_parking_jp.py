from scrapy.spiders import SitemapSpider

from locations.categories import Categories, Extras, PaymentMethods, apply_category, apply_yes_no
from locations.hours import DAYS, OpeningHours
from locations.structured_data_spider import StructuredDataSpider


class MeitetsuKyoshoParkingJPSpider(SitemapSpider, StructuredDataSpider):
    name = "meitetsu_kyosho_parking_jp"
    item_attributes = {"brand": "名鉄協商パーキング", "brand_wikidata": "Q11415765", "name": "名鉄協商パーキング"}
    sitemap_urls = ["https://mkp.jp/sitemap_coin_detail.xml"]
    # the sitemap also lists each lot's /sp/ page, a copy of the same lot
    sitemap_rules = [(r"^https://mkp\.jp/search/detail/", "parse_sd")]
    wanted_types = ["ParkingFacility"]
    # the company's central number and account
    drop_attributes = {"phone", "twitter"}

    def post_process_item(self, item, response, ld_data, **kwargs):
        # a closed lot's page stays up, its photo replaced by a "this car park has closed" picture
        if item["image"].endswith("/close_park.gif"):
            return
        item["ref"] = response.url.rsplit("/", 1)[1]
        item["website"] = response.url
        item["branch"] = response.xpath("//h1/text()").get()
        item["name"] = None
        item["city"] = item["city"].removeprefix(item["state"])
        if "noimage" in item["image"]:
            item["image"] = None

        # the header greys out the vehicles a lot doesn't take; every lot takes either cars or bicycles
        if response.xpath('//li[not(@class="disabled")]/svg[@class="bycele"]'):
            apply_category(Categories.BICYCLE_PARKING, item)
        else:
            apply_category(Categories.PARKING, item)
        if capacity := response.xpath('//dt[text()="台数"]/following-sibling::dd[1]/text()').get():
            item["extras"]["capacity"] = capacity.removesuffix("台")
        apply_yes_no(
            PaymentMethods.CREDIT_CARDS,
            item,
            bool(response.xpath('//li[not(@class="disabled")]/img[@alt="クレジットカード"]')),
            False,
        )
        # the brand entry tags car parks only, so bicycle parks need it too
        apply_yes_no(Extras.FEE, item, True)

        # structured data gives a lot's hours only when they aren't all day
        hours = "".join(response.xpath('//th[text()="営業時間"]/following-sibling::td//text()').getall()).split()
        if hours in (["24時間"], ["00:00", "～", "00:00"]):
            item["opening_hours"] = OpeningHours()
            item["opening_hours"].add_days_range(DAYS, "00:00", "23:59")
        yield item
