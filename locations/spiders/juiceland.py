from scrapy.http import TextResponse

from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class JuicelandSpider(StructuredDataSpider):
    name = "juiceland"
    item_attributes = {"brand": "JuiceLand", "brand_wikidata": "Q123022671", "country": "US"}
    allowed_domains = ["juiceland.com"]
    start_urls = ["https://www.juiceland.com/all-locations/"]
    wanted_types = ["FoodEstablishment"]
    search_for_phone = False
    search_for_facebook = False
    search_for_twitter = False
    drop_attributes = {"image"}

    def parse(self, response: TextResponse, **kwargs):
        yield from response.follow_all(css="span.store-info > a", callback=self.parse_sd)

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs):
        script = response.xpath('//script[contains(text(), "lng")]/text()')
        item["lat"] = script.re_first(r'lat":"([\d.\-]+)"')
        item["lon"] = script.re_first(r'lng":"([\d.\-]+)"')
        yield item
