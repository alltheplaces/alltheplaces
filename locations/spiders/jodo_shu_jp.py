import re
from typing import Iterable
from urllib.parse import quote

from scrapy import Spider
from scrapy.http import Request, Response

from locations.categories import Categories, Extras, apply_category
from locations.google_url import extract_google_position
from locations.items import Feature
from locations.structured_data_spider import extract_facebook, extract_instagram, extract_twitter

POSTCODE_ADDRESS_RE = re.compile(r"〒\s*(\d{3}-\d{4})\s*(.*)")


class JodoShuJPSpider(Spider):
    name = "jodo_shu_jp"
    item_attributes = {"operator": "浄土宗", "operator_wikidata": "Q912208"}
    start_urls = ["https://otera.jodo.or.jp/temple/"]

    def parse(self, response: Response) -> Iterable[Request]:
        for pref in response.xpath('//select[@name="pref"]//option[@value != ""]/@value').getall():
            yield response.follow(f"/temple/?s=&post_type=temple&pref={quote(pref)}", callback=self.parse_list)

    def parse_list(self, response: Response) -> Iterable[Request]:
        for url in response.xpath('//div[@id="main"]//div[@class="txt"]/a/@href').getall():
            yield response.follow(url, callback=self.parse_temple)
        if next_page := response.xpath('//div[@id="pagenation"]//a[contains(text(), "次へ")]/@href').get():
            yield response.follow(next_page, callback=self.parse_list)

    def parse_temple(self, response: Response) -> Iterable[Feature]:
        fields = {
            row.xpath("normalize-space(./th)").get(): row.xpath("normalize-space(./td)").get()
            for row in response.xpath('//table[@class="tb_style02"]//tr')
        }

        item = Feature()
        item["ref"] = fields["寺院番号"]
        item["name"] = response.xpath('//div[@id="main"]//div[@class="ttl"]/text()').get().strip()
        item["website"] = response.xpath('//table[@class="tb_style02"]//tr[th="URL"]/td/a/@href').get() or response.url
        if address := fields.get("所在地"):
            if m := POSTCODE_ADDRESS_RE.match(address):
                item["postcode"], item["addr_full"] = m.groups()
            else:
                item["addr_full"] = address
        if phone := fields.get("TEL"):
            item["phone"] = phone
        if (fax := fields.get("FAX")) and fax != item.get("phone"):
            item["extras"][Extras.FAX.value] = fax

        for sns in response.css("div.sns"):
            extract_facebook(item, sns)
            extract_twitter(item, sns)
            extract_instagram(item, sns)
        extract_google_position(item, response)

        apply_category(Categories.PLACE_OF_WORSHIP, item)
        item["extras"]["religion"] = "buddhist"
        item["extras"]["denomination"] = "jodo_shu"

        yield item
