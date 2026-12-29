from json import loads

from scrapy.http import Response

from locations.items import set_planned
from locations.spiders.hyundai_gb import HyundaiGBSpider


class HyundaiITSpider(HyundaiGBSpider):
    name = "hyundai_it"
    allowed_domains = ["www.hyundai.com"]
    start_urls = ["https://www.hyundai.com/it/it/promozioni-offerte/guida-all-acquisto/concessionari-hyundai.html"]

    def extract_json(self, response: Response) -> list:
        js_blob = response.xpath('//div[@data-js-module="dealer-locator"]/@data-js-content').get()
        json_dict = loads(js_blob)
        return json_dict["dealers"]["it"]

    def post_process_item(self, item, response, feature):
        if feature.get("addressLine1") in ("COMING SOON", "COOMING SOON"):
            set_planned(item)
            feature["addressLine1"] = None
            if feature.get("addressLine2") == feature.get("city"):
                feature["addressLine2"] = None
        yield from super().post_process_item(item, response, feature)
