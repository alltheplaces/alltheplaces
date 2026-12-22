from scrapy import Request
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.items import Feature


class SanParkJPSpider(SitemapSpider):
    name = "san_park_jp"
    item_attributes = {"brand": "SANパーク", "brand_wikidata": "Q135285806", "name": "SANパーク"}
    sitemap_urls = ["https://sanpark.jp/sitemap.xml"]
    # the sitemap lists the area pages, which link to their lots
    sitemap_rules = [(r"/search/[0-9a-f]{13}/$", "parse_area")]

    def parse_area(self, response):
        for href in response.xpath('//a[re:test(@href, "^/search/[0-9a-f]{13}/\\d+/$")]/@href').getall():
            yield Request(response.urljoin(href), self.parse_lot)

    def parse_lot(self, response):
        item = Feature()
        item["ref"] = response.xpath('//span[@id="pno_field"]/text()').get()
        item["branch"] = response.xpath('//span[@itemprop="name"]/text()').get()
        item["addr_full"] = response.xpath('//span[@itemprop="address"]/text()').get()
        item["lat"] = response.xpath('//span[@itemprop="geo.latitude"]/text()').get()
        item["lon"] = response.xpath('//span[@itemprop="geo.longitude"]/text()').get()
        item["website"] = response.url

        # "車:14台", "(内・月極)車:8台": the first line counts all spaces, the second those let by the month
        spaces = response.xpath('//th[text()="駐車場台数"]/following-sibling::td/p/text()').getall()
        counts = dict(kind.split(":") for kind in spaces[0].split())
        for kind, category in (
            ("車", Categories.PARKING),
            ("自転車", Categories.BICYCLE_PARKING),
            ("バイク", Categories.MOTORCYCLE_PARKING),
        ):
            if kind in counts:
                apply_category(category, item)
                item["extras"]["capacity"] = counts[kind].removesuffix("台")
                break
        # a lot with no hourly prices lets all its spaces by the month
        if len(spaces) > 1 and not response.xpath(
            '//th[text()="時間料金"]/following-sibling::td/text()[normalize-space()]'
        ):
            item["extras"]["access"] = "permit"
        apply_yes_no(Extras.FEE, item, True)
        yield item
