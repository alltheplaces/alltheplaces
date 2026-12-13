import unicodedata
from typing import Any, Iterable

from scrapy import Request, Spider
from scrapy.http import Response

from locations.categories import Categories, Sells, apply_category, apply_yes_no
from locations.hours import DAYS_JP, OpeningHours
from locations.items import Feature

BRANDS = ["コメリパワー", "コメリハード&グリーン", "コメリPRO"]


class KomeriJPSpider(Spider):
    name = "komeri_jp"
    item_attributes = {"brand": "コメリ", "brand_wikidata": "Q11302690"}
    start_urls = ["https://www.komeri.com/shop/storeSearch/SelectPref.aspx"]

    def parse(self, response: Response, **kwargs: Any) -> Iterable[Request]:
        yield from response.follow_all(css='a[href*="CtiySelect.aspx"]', callback=self.parse_prefecture)

    def parse_prefecture(self, response: Response) -> Iterable[Request]:
        yield from response.follow_all(css='a[href*="StoreSelect.aspx"]', callback=self.parse_city)

    def parse_city(self, response: Response) -> Iterable[Request]:
        for store in response.css(".table-store-select"):
            # Komeri Reform counters share the address of the home centre they sit in
            if store.css("h3::text").get().startswith("コメリリフォーム"):
                continue
            yield response.follow(store.css('a[href*="storeDetail.aspx"]::attr(href)').get(), callback=self.parse_store)

    def parse_store(self, response: Response) -> Iterable[Feature]:
        item = Feature()
        item["ref"] = response.url.split("id=")[1].split("&")[0]
        item["website"] = f"https://www.komeri.com/shop/storeSearch/storeDetail.aspx?id={item['ref']}"
        name = unicodedata.normalize("NFKC", response.css("h2.store-nm span::text").get())
        for brand in BRANDS:
            if name.startswith(brand):
                item["name"] = brand
                item["branch"] = name.removeprefix(brand).removesuffix("店")
                break
        else:
            # Athena (アテーナ) home fashion stores are a different concept
            return
        item["phone"] = response.css("td.tel a::text").get()
        item["postcode"] = response.xpath('//th[text()="郵便番号"]/following-sibling::td/text()').get()
        item["addr_full"] = response.xpath('//th[text()="住所"]/following-sibling::td/text()').get()

        item["opening_hours"] = OpeningHours()
        hours_header = response.xpath('//th[starts-with(text(), "営業時間")]')
        rows = hours_header.xpath("following-sibling::td/text() | ../following-sibling::tr[position() < 7]/td/text()")
        for row in rows.getall():
            day, hours = row.split(maxsplit=1)
            if hours == "定休日":
                item["opening_hours"].set_closed(DAYS_JP[day[0]])
            else:
                item["opening_hours"].add_range(DAYS_JP[day[0]], *hours.split("～"))

        services = response.css("ul.service-list li::text").getall()
        apply_yes_no(Sells.ALCOHOL, item, "酒類販売" in services)
        apply_category(Categories.SHOP_DOITYOURSELF, item)

        yield item
