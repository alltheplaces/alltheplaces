from scrapy.http import Response

from locations.hours import DAYS_ES
from locations.items import Feature
from locations.spiders.euromaster_fr import EuromasterFRSpider


class EuromasterESSpider(EuromasterFRSpider):
    name = "euromaster_es"
    start_urls = ["https://www.euromaster-neumaticos.es/centros"]
    shop_link_text = "Ver detalles"
    days = DAYS_ES

    def post_process_item(self, item: Feature, response: Response, ld_data: dict, **kwargs):
        for item in super().post_process_item(item, response, ld_data, **kwargs):
            if "/centros/andorra/" in response.url:
                item["country"] = "AD"
                item["postcode"] = None
            yield item
