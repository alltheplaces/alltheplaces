from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.linked_data_parser import LinkedDataParser
from locations.structured_data_spider import StructuredDataSpider


class LazeoFRBELUSpider(SitemapSpider, StructuredDataSpider):
    name = "lazeo_fr_be_lu"
    item_attributes = {"brand": "Lazeo", "brand_wikidata": "Q120885799"}
    sitemap_urls = ["https://www.lazeo.com/wpseo_locations-sitemap1.xml"]
    sitemap_rules = [(r"lazeo\.com/centres/lazeo-", "parse")]
    wanted_types = [["Organization", "Place"]]
    name_is_branch = True
    # The site publishes Hasselt's coordinates for these two centres; exclude them until fixed upstream
    blacklisted_urls = {
        "https://www.lazeo.com/centres/lazeo-anvers/",
        "https://www.lazeo.com/centres/lazeo-liege/",
    }

    def iter_linked_data(self, response):
        # The location node references its PostalAddress by @id; inline it so parse_ld sees the full address
        nodes = {
            node.get("@id"): node
            for node in LinkedDataParser.iter_linked_data(response, self.json_parser)
            if isinstance(node, dict)
        }
        for ld_obj in super().iter_linked_data(response):
            address = ld_obj.get("address")
            if isinstance(address, dict) and address.get("@id") in nodes:
                ld_obj["address"] = nodes[address["@id"]]
            yield ld_obj

    def post_process_item(self, item, response, ld_data):
        if response.url in self.blacklisted_urls:
            return
        apply_category(Categories.SHOP_BEAUTY_LASER_HAIR_REMOVAL, item)
        oh = item["opening_hours"]
        for rule in ld_data.get("openingHoursSpecification") or []:
            if rule.get("opens") == "00:00" and rule.get("closes") == "00:00":
                days = rule.get("dayOfWeek") or []
                oh.set_closed(days if isinstance(days, list) else [days])
        yield item
