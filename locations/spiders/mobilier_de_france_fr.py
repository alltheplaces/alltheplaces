from scrapy.linkextractors import LinkExtractor
from scrapy.spiders import CrawlSpider, Rule

from locations.categories import Categories, apply_category
from locations.hours import CLOSED_FR, DAYS_FR, OpeningHours
from locations.structured_data_spider import StructuredDataSpider


class MobilierDeFranceFRSpider(CrawlSpider, StructuredDataSpider):
    name = "mobilier_de_france_fr"
    item_attributes = {"brand": "Mobilier de France", "brand_wikidata": "Q48759410"}
    allowed_domains = ["www.mobilierdefrance.com"]
    start_urls = ["https://www.mobilierdefrance.com/magasin/"]
    time_format = "%H:%M:%S"
    json_parser = "json5"
    rules = [
        Rule(LinkExtractor(allow=r"/magasin/[^/]+/[^/]+/$"), follow=False, callback="parse_sd"),
    ]

    def post_process_item(self, item, response, ld_data):
        apply_category(Categories.SHOP_FURNITURE, item)
        item["ref"] = item["website"] = response.url
        item["branch"] = item.pop("name").removeprefix("Mobilier de France").split(",")[0].strip() or item["city"]
        if not item.get("phone"):
            item.pop("phone", None)
        # The JSON-LD openingHoursSpecification flattens split sessions into a single range;
        # the on-page hours table has the real detailed hours (e.g. lunch break).
        hours = "; ".join(
            " ".join(cell.strip().rstrip(" :") for cell in row.css("td::text").getall())
            for row in response.css("table.tab_horaires tr")
        )
        oh = OpeningHours()
        oh.add_ranges_from_string(hours, days=DAYS_FR, closed=CLOSED_FR)
        item["opening_hours"] = oh
        yield item
