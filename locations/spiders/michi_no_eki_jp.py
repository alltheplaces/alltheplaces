from scrapy.linkextractors import LinkExtractor
from scrapy.spiders import CrawlSpider, Rule

from locations.categories import Categories, Extras, Fuel, apply_category, apply_yes_no
from locations.google_url import extract_google_position
from locations.items import Feature

FACILITIES = {
    "01": [Extras.ATM],
    "02": ["infant_bed"],
    "03": ["restaurant"],
    "04": ["cafe"],
    "05": ["accommodation"],
    "06": ["amenity=public_bath", "bath:type=onsen"],
    "07": ["camp_site"],
    "08": ["leisure=park"],
    "09": ["viewpoint"],
    "10": ["museum"],
    "11": [Fuel.GASOLINE],
    "12": [Fuel.ELECTRIC],
    "13": [Extras.WIFI],
    "14": [Extras.SHOWERS],
    "16": ["tourism=information"],
    "17": [Extras.TOILETS_WHEELCHAIR],
    "18": ["shop=gift"],
}


class MichiNoEkiJPSpider(CrawlSpider):
    name = "michi_no_eki_jp"
    item_attributes = {"brand": "道の駅", "brand_wikidata": "Q1187691"}
    allowed_domains = ["www.michi-no-eki.jp"]
    start_urls = ["https://www.michi-no-eki.jp/stations/search/all/all/all"]
    rules = [Rule(LinkExtractor(allow=r"/stations/views/\d+$"), callback="parse_station")]

    def parse_station(self, response):
        info = {
            row.xpath("normalize-space(dt)").get(): row.xpath("normalize-space(dd)").get()
            for row in response.css("div.info dl")
        }
        item = Feature()
        item["ref"] = response.url.rsplit("/", 1)[1]
        website = response.xpath('//dl[dt[normalize-space()="ホームページ"]]/dd/a/@href').get("").strip()
        if website and "://" not in website and "." in website:
            website = "https://" + website
        if website.startswith("http"):
            item["website"] = website
        item["name"] = info["道の駅名"]
        if " " in info["所在地"]:
            item["postcode"], item["addr_full"] = info["所在地"].split(" ", 1)
        else:
            item["addr_full"] = info["所在地"]
        item["phone"] = info.get("TEL")
        extract_google_position(item, response)
        apply_category(Categories.HIGHWAY_SERVICES, item)
        for src in response.css('img[src*="/stations/facility"]::attr(src)').getall():
            icon = src.rsplit("/", 1)[1]
            if "_off" not in icon:
                for tag in FACILITIES.get(icon.removeprefix("facility").removesuffix(".svg"), []):
                    apply_yes_no(tag, item, True)
        yield item
