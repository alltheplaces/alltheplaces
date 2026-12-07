from scrapy.spiders import SitemapSpider

from locations.categories import Categories, Extras, Sells, apply_category, apply_yes_no
from locations.hours import DAYS, OpeningHours
from locations.items import Feature


class MyBasketJPSpider(SitemapSpider):
    name = "my_basket_jp"
    item_attributes = {"brand": "まいばすけっと", "brand_wikidata": "Q11278154"}
    sitemap_urls = ["https://www.mybasket.co.jp/sitemap.xml"]
    sitemap_rules = [(r"/shop/detail/\d+\.html$", "parse")]

    def parse(self, response):
        item = Feature()
        item["ref"] = item["website"] = response.url
        item["branch"] = response.xpath('//span[contains(@class, "rt_cf_s_tenpo_nm_kanji")]/text()').get()
        item["addr_full"] = response.xpath('//p[@class="rt_cf_s_tenpo_jusho"]/text()').get()
        item["phone"] = response.xpath('//dd[contains(@class, "rt_cf_s_phone_number ")]/text()').get()
        item["lat"] = response.xpath('//div[@class="di_none rt_cf_s_tenpo_zahyo_hokui"]/text()').get()
        item["lon"] = response.xpath('//div[@class="di_none rt_cf_s_tenpo_zahyo_tokei"]/text()').get()

        if hours := response.xpath('//p[contains(@class, "rt_cf_s_kaiten_heiten_jikan")]/text()').get():
            item["opening_hours"] = OpeningHours()
            item["opening_hours"].add_days_range(DAYS, *hours.split("-"), time_format="%H%M")

        services = " ".join(response.xpath('//li[contains(@class, "mod-tag")]/@class').getall())
        apply_yes_no(Sells.ALCOHOL, item, "rt_cf_s_sake_flg" in services)
        apply_yes_no(Sells.TOBACCO, item, "rt_cf_s_tabako_flg" in services)
        apply_yes_no(Extras.ATM, item, "rt_cf_s_atm_flg" in services)
        apply_yes_no(Extras.PARKING, item, "rt_cf_s_chushajo_flg" in services)
        apply_yes_no(Extras.SELF_CHECKOUT, item, "rt_cf_s_self_checkout" in services)

        apply_category(Categories.SHOP_SUPERMARKET, item)
        yield item
