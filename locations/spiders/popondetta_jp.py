import re
import unicodedata
from typing import Iterable

from scrapy import Spider
from scrapy.http import Response

from locations.categories import PaymentMethods, apply_yes_no
from locations.hours import DAYS, OpeningHours
from locations.items import Feature

# Columns of the card payments table, after the store name.
PAYMENT_COLUMNS = [
    PaymentMethods.CREDIT_CARDS,
    PaymentMethods.ICSF,
    PaymentMethods.ID,
    PaymentMethods.QUICPAY,
    PaymentMethods.WAON,
    PaymentMethods.DEBIT_CARDS,
    PaymentMethods.PAYPAY,
]


class PopondettaJPSpider(Spider):
    name = "popondetta_jp"
    item_attributes = {"brand": "ポポンデッタ", "brand_wikidata": "Q11339278"}
    start_urls = ["https://www.popondetta.com/map.html"]

    def parse(self, response: Response) -> Iterable[Feature]:
        payments = {}
        for row in response.xpath("//table[not(@summary)]//tr[td[2]][not(th)]"):
            name, *flags = [cell.xpath("normalize-space(.)").get() for cell in row.xpath("./td")]
            payments[name] = flags

        for name_cell in response.xpath(
            '//table[@summary="店舗一覧"]//td[a[contains(@href, "/index.html") and not(starts-with(@href, "http"))]]'
        ):
            address, phone, hours = [
                unicodedata.normalize("NFKC", " ".join(cell.xpath(".//text()").getall()))
                for cell in name_cell.xpath("./following-sibling::td")[:3]
            ]
            item = Feature()
            item["ref"] = name_cell.xpath("./a/@href").get().split("/")[0]
            item["website"] = response.urljoin(name_cell.xpath("./a/@href").get())
            item["branch"] = name_cell.xpath("normalize-space(./a[1])").get()
            item["postcode"], item["addr_full"] = re.match(r"\s*〒\s*([\d-]+)\s*(.+)", address, re.S).groups()
            item["phone"] = phone
            # Hours that differ between weekdays and weekends/holidays are written as free text.
            if times := re.fullmatch(r"\s*(\d{1,2}:\d{2})~(\d{1,2}:\d{2})\s*", hours):
                item["opening_hours"] = OpeningHours()
                item["opening_hours"].add_days_range(DAYS, *times.groups())
            for method, flag in zip(PAYMENT_COLUMNS, payments.get(item["branch"], [])):
                apply_yes_no(method, item, "○" in flag)
            yield item
