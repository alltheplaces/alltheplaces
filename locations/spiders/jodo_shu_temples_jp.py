import re
from typing import Any, AsyncIterator

from scrapy import Request, Spider
from scrapy.http import Response

from locations.categories import Categories, Extras, apply_category
from locations.items import Feature


class JodoShuTemplesJPSpider(Spider):
    name = "jodo_shu_temples_jp"
    item_attributes = {"operator": "浄土宗", "operator_wikidata": "Q912208"}
    handle_httpstatus_list = [404]

    # The search pages repeat some temples and skip others, so walk the temple numbers instead.
    # Temple numbers are an area code from 01 to 47 and a running number with small gaps.
    async def start(self) -> AsyncIterator[Request]:
        for area in range(1, 48):
            yield Request(
                f"https://otera.jodo.or.jp/temple/{area:02}-000/",
                cb_kwargs={"area": area, "number": 0, "misses": 0},
            )

    def parse(self, response: Response, area: int, number: int, misses: int) -> Any:
        if response.status == 404:
            misses += 1
        else:
            misses = 0
            yield self.parse_temple(response)
        if misses < 30:
            yield Request(
                f"https://otera.jodo.or.jp/temple/{area:02}-{number + 1:03}/",
                cb_kwargs={"area": area, "number": number + 1, "misses": misses},
            )

    def parse_temple(self, response: Response) -> Feature:
        info = {
            row.xpath("normalize-space(th)").get(): row.xpath("td")
            for row in response.xpath('//table[@class="tb_style02"]/tr')
        }

        item = Feature()
        item["ref"] = info["寺院番号"].xpath("normalize-space()").get()
        item["name"] = info["寺号"].xpath("normalize-space()").get()

        if address := info.get("所在地"):
            address = address.xpath("normalize-space()").get()
            if m := re.match(r"〒\s*(\d{3}-?\d{4})\s*(.+)", address):
                item["postcode"], address = m.groups()
            item["addr_full"] = address
        if phone := info.get("TEL"):
            item["phone"] = phone.xpath("normalize-space()").get()
        if fax := info.get("FAX"):
            item["extras"][Extras.FAX.value] = fax.xpath("normalize-space()").get()

        if homepage := info.get("URL"):
            item["website"] = homepage.xpath(".//a/@href").get()
        else:
            item["website"] = response.url

        item["image"] = response.xpath('//div[@class="temple_pict"]//a/@href').get()

        if coords := re.search(
            r"!2d(-?\d+\.\d+)!3d(-?\d+\.\d+)", response.xpath('//div[@id="map"]/iframe/@src').get() or ""
        ):
            item["lon"], item["lat"] = coords.groups()

        apply_category(Categories.PLACE_OF_WORSHIP, item)
        item["extras"]["religion"] = "buddhist"
        item["extras"]["denomination"] = "jodo_shu"

        return item
