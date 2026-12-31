import json

from locations.categories import Categories, apply_category
from locations.hours import DAYS_FR, OpeningHours
from locations.json_blob_spider import JSONBlobSpider


class RenmansBESpider(JSONBlobSpider):
    name = "renmans_be"
    item_attributes = {"brand": "Renmans", "brand_wikidata": "Q63184410"}
    start_urls = ["https://www.renmans.be/fr/boucheries"]
    name_is_branch = True

    def extract_json(self, response):
        return json.loads(response.xpath('//script[@data-drupal-selector="drupal-settings-json"]/text()').get())[
            "stores"
        ]["stores"]

    def pre_process_data(self, feature):
        feature["ref"] = feature["link"].rsplit("/", 1)[1]
        feature["website"] = feature.pop("link")
        feature["street_address"] = feature.pop("address")

    def post_process_item(self, item, response, feature):
        apply_category(Categories.SHOP_BUTCHER, item)

        yield response.follow(item["website"], callback=self.parse_store, cb_kwargs={"item": item})

    def parse_store(self, response, item):
        item["extras"]["website:fr"] = item["website"]
        item["extras"]["website:nl"] = response.xpath('//link[@rel="alternate"][@hreflang="nl"]/@href').get()
        item["phone"] = response.xpath('//div[@class="phone"]/a/@href').get()

        item["opening_hours"] = OpeningHours()
        for row in response.xpath('//table[contains(@class, "tblopenhours")]/tbody/tr'):
            day = DAYS_FR[row.xpath('./td[@class="day"]/text()').get()]
            if row.xpath('.//div[@class="closed"]'):
                item["opening_hours"].set_closed(day)
            else:
                item["opening_hours"].add_range(day, *row.xpath('.//div[@class="field--item"]/text()').getall())

        yield item
