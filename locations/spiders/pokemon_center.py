from scrapy.linkextractors import LinkExtractor
from scrapy.spiders import CrawlSpider, Rule

from locations.categories import Categories, apply_category
from locations.google_url import extract_google_position
from locations.hours import DAYS_JP, OpeningHours
from locations.structured_data_spider import StructuredDataSpider


class PokemonCenterSpider(CrawlSpider, StructuredDataSpider):
    name = "pokemon_center"
    item_attributes = {"brand": "ポケモンセンター", "brand_wikidata": "Q89673816"}
    start_urls = ["https://www.pokemon.co.jp/shop/"]
    rules = [Rule(LinkExtractor(allow=r"/ja/shop/pokemon(?:center|store)-[\w-]+/$"), callback="parse_sd")]
    wanted_types = ["Store"]
    # Every page links the brand-wide account
    drop_attributes = {"twitter"}
    # Every store page is on shop.pokemon.co.jp, which would make every country JP
    skip_auto_cc_domain = True

    def post_process_item(self, item, response, ld_data):
        item["name"] = item["name"].split(" | ")[0]
        extract_google_position(item, response)
        # streetAddress holds the whole address, postcode and prefecture included
        item["addr_full"] = item.pop("street_address")
        # The Bangkok page gives addressCountry "JP"; Japanese addresses start with the 〒 postcode mark
        in_japan = "〒" in item["addr_full"]
        if item["country"] == "JP" and not in_japan:
            item.pop("country")
        for lang in ("ja", "en"):
            item["extras"][f"website:{lang}"] = response.xpath(
                f'//link[@rel="alternate"][@hreflang="{lang}"]/@href'
            ).get()
        item["website"] = item["extras"]["website:ja"] if in_japan else item["extras"]["website:en"]
        hours = response.xpath('//dt[text()="営業時間"]/following-sibling::dd[1]/text()').getall()
        # add_ranges_from_string drops a day range followed by a listed day ("月曜日 - 木曜日, 日曜日")
        if not any("," in line for line in hours):
            item["opening_hours"] = OpeningHours()
            for line in hours:
                item["opening_hours"].add_ranges_from_string(line, days=DAYS_JP)
        apply_category(Categories.SHOP_TOYS, item)
        yield item
