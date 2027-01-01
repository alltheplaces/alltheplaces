from scrapy.http import TextResponse

from locations.hours import OpeningHours
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class JuicelandSpider(StructuredDataSpider):
    name = "juiceland"
    item_attributes = {"name": "JuiceLand", "brand": "JuiceLand", "brand_wikidata": "Q123022671", "country": "US"}
    allowed_domains = ["juiceland.com"]
    start_urls = ["https://www.juiceland.com/all-locations/"]
    wanted_types = ["FoodEstablishment"]
    name_is_branch = True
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
        item["postcode"] = item["postcode"].removeprefix("TX ")

        # The microdata labels Saturday "Su" and disagrees with the displayed hours on some pages
        item["opening_hours"] = OpeningHours()
        hours = response.css("div.single-wpsl__right-hours")[0].xpath("text()").getall()
        item["opening_hours"].add_ranges_from_string(" ".join(hours))

        yield item
