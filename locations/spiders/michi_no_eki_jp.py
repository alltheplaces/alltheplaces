import re

from scrapy.linkextractors import LinkExtractor
from scrapy.spiders import CrawlSpider, Rule

from locations.categories import Categories, Extras, Fuel, apply_category, apply_yes_no
from locations.google_url import extract_google_position
from locations.hours import DAYS, OpeningHours
from locations.items import Feature

FACILITIES = {
    "01": [Extras.ATM],
    "02": [Extras.BABY_CHANGING_TABLE],
    "06": ["bath:type=onsen"],
    "11": [Fuel.GASOLINE],
    "12": [Fuel.ELECTRIC],
    "13": [Extras.WIFI],
    "14": [Extras.SHOWERS],
    "17": [Extras.TOILETS_WHEELCHAIR],
}


class MichiNoEkiJPSpider(CrawlSpider):
    name = "michi_no_eki_jp"
    item_attributes = {"extras": {"network": "道の駅", "network:wikidata": "Q1187691"}}
    allowed_domains = ["www.michi-no-eki.jp"]
    start_urls = ["https://www.michi-no-eki.jp/stations/search/all/all/all"]
    rules = [
        Rule(LinkExtractor(allow=r"/stations/search/all/all/all\?page=\d+$")),
        Rule(LinkExtractor(allow=r"/stations/views/\d+$"), callback="parse_station"),
    ]

    def parse_station(self, response):
        info = {
            row.xpath("normalize-space(dt)").get(): row.xpath("normalize-space(dd)").get()
            for row in response.css("div.info dl")
        }
        item = Feature()
        item["ref"] = response.url.rsplit("/", 1)[1]
        item["website"] = response.xpath('//dl[dt[normalize-space()="ホームページ"]]/dd/a/@href').get()
        item["name"] = info["道の駅名"]
        if " " in info["所在地"]:
            item["postcode"], item["addr_full"] = info["所在地"].split(" ", 1)
        else:
            item["addr_full"] = info["所在地"]
        item["phone"] = info.get("TEL")
        extract_google_position(item, response)
        # Only a single daily range; seasonal, per-facility and closed day notes are skipped
        if hours := re.fullmatch(r"(\d+:\d\d)[～〜~](\d+:\d\d)", info.get("営業時間", "")):
            item["opening_hours"] = OpeningHours()
            item["opening_hours"].add_days_range(DAYS, *hours.groups())
        apply_category(Categories.HIGHWAY_SERVICES, item)
        for src in response.css('img[src*="/stations/facility"]::attr(src)').getall():
            icon = src.rsplit("/", 1)[1]
            if "_off" not in icon:
                for tag in FACILITIES.get(icon.removeprefix("facility").removesuffix(".svg"), []):
                    apply_yes_no(tag, item, True)
        yield item
