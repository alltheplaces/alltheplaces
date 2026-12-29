import asyncio

import chompjs
from scrapy import Spider
from scrapy.exceptions import DownloadFailedError, DownloadTimeoutError

from locations.categories import Categories, PaymentMethods, apply_category, apply_yes_no
from locations.items import Feature


class TmpcJPSpider(Spider):
    name = "tmpc_jp"
    item_attributes = {"operator": "公益財団法人東京都道路整備保全公社"}
    start_urls = ["https://www.tmpc.or.jp/04_parking/tabid753.html?cl=search&cmid=739"]

    async def parse(self, response):
        script = response.xpath('//script[contains(., "var markerData =")]/text()').get()
        markers = chompjs.parse_js_object(script.split("var markerData =", 1)[1])
        sites = {}
        for marker in markers:
            name = marker["name"]
            item = Feature(ref=marker["pdid"], name=name, lat=marker["lat"], lon=marker["lng"])
            item["extras"]["operator:type"] = "government"
            apply_category(Categories.MOTORCYCLE_PARKING if "オートバイ" in name else Categories.PARKING, item)
            sites[name] = item

        async for page in self.result_pages(response):
            for result in page.css(".parkingResult"):
                name = result.css(".title::text").get().strip()
                if not (item := sites.pop(name, None)):
                    continue

                capacity = 0
                for section in ("teiki", "jikan"):
                    spaces = result.css(f"tr.{section}").xpath('.//th[.="収容台数"]/following-sibling::td/text()').get()
                    if spaces == "-" and section == "jikan":
                        item["extras"]["access"] = "permit"
                    elif spaces and spaces != "-":
                        capacity += int(spaces.removesuffix("台"))
                if capacity:
                    item["extras"]["capacity"] = str(capacity)

                icons = result.css("img::attr(alt)").getall()
                if "24時間営業" in icons:
                    item["opening_hours"] = "24/7"
                apply_yes_no(PaymentMethods.CREDIT_CARDS, item, "クレジットカード利用可" in icons)
                apply_yes_no(PaymentMethods.SUICA, item, "Suica・PASMO利用可" in icons)
                apply_yes_no(PaymentMethods.PASMO, item, "Suica・PASMO利用可" in icons)
                yield item

        # The map includes sites without a published table.
        for item in sites.values():
            yield item

    async def result_pages(self, response):
        yield response
        # The map's detail links return 404, but the parking guides link to static results.
        for path in ("/04_parking/public/", "/04_parking/public/time/pb_30free.html"):
            try:
                guide = await self.crawler.engine.download_async(response.follow(path))
            except (DownloadFailedError, DownloadTimeoutError):
                continue
            links = guide.css('a[href*="tabid753.html?keyword="]::attr(href)').getall()
            requests = [self.crawler.engine.download_async(guide.follow(link)) for link in links]
            for request in asyncio.as_completed(requests):
                try:
                    yield await request
                except (DownloadFailedError, DownloadTimeoutError):
                    continue
