from typing import Any

from scrapy.http import Response

from locations.camoufox_spider import CamoufoxSpider
from locations.hours import OpeningHours
from locations.items import Feature
from locations.settings import DEFAULT_CAMOUFOX_SETTINGS_FOR_CLOUDFLARE_TURNSTILE
from locations.spiders.chiquito_gb import decode_email


class PnaZASpider(CamoufoxSpider):
    name = "pna_za"
    allowed_domains = ["www.pna.co.za"]
    start_urls = ["https://www.pna.co.za/pna-locations/"]
    item_attributes = {"brand": "PNA", "brand_wikidata": "Q126911439"}
    custom_settings = DEFAULT_CAMOUFOX_SETTINGS_FOR_CLOUDFLARE_TURNSTILE
    handle_httpstatus_list = [403]
    captcha_type = "cloudflare_turnstile"
    captcha_selector_indicating_success = '//*[@class="goreview-store-grid"]'
    requires_proxy = True

    def parse(self, response: Response, **kwargs: Any) -> Any:
        for store in response.xpath('//*[@class="goreview-store-card"]'):
            name = store.xpath('.//*[@class="goreview-store-name"]/text()').get()
            if name == "PNA Head Office":
                continue
            item = Feature()
            item["branch"] = name.removeprefix("PNA ")
            item["city"] = store.xpath('.//*[@class="goreview-store-city"]/text()').get()
            item["ref"] = f'{name}, {item["city"]}'
            item["addr_full"] = store.xpath('.//*[@class="goreview-store-address"]/text()').get()
            item["state"] = store.xpath("./@data-province").get().title().replace("Kwazulu", "KwaZulu")
            item["phone"] = store.xpath('.//a[contains(@href, "tel:")]/@href').get()
            if email := store.xpath(".//@data-cfemail").get():
                item["email"] = decode_email(email)
            # data-lat/data-lng are not used: they come from Google Places (see the maps.google.com?cid= links).

            item["opening_hours"] = OpeningHours()
            for row in store.xpath('.//*[@class="goreview-store-times"]//tr'):
                day, times = row.xpath("./td/text()").getall()
                if times == "Closed":
                    item["opening_hours"].set_closed(day)
                else:
                    item["opening_hours"].add_range(day, *times.split(" - "))
            yield item
