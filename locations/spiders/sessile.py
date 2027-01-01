from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature, SocialMedia, set_social_media
from locations.linked_data_parser import LinkedDataParser
from locations.structured_data_spider import StructuredDataSpider


class SessileSpider(SitemapSpider, StructuredDataSpider):
    name = "sessile"
    item_attributes = {"network": "Sessile", "network_wikidata": "Q143299183"}
    sitemap_urls = ["https://www.sessile.fr/post-sitemap.xml"]
    sitemap_rules = [(r"/trouvez-votre-fleuriste/[^/]+/$", "parse_sd")]
    wanted_types = ["Florist"]
    # Shops without their own contacts must not get those of sessile.fr
    search_for_email = False
    search_for_phone = False
    search_for_facebook = False
    search_for_twitter = False
    search_for_payment_accepted = False

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item["ref"] = response.url.split("/")[-2]
        if item["ref"].startswith("votre-studio-floral"):
            return  # Delivery-only listings, not physical shops
        for link in ld_data.get("sameAs", []):
            if "instagram.com" in link and "%20" not in link:  # %20: a display name, not a handle
                set_social_media(item, SocialMedia.INSTAGRAM, link)
            elif "place_id:" in link:
                item["extras"]["ref:google:place_id"] = link.split("place_id:")[1]
                # Coordinates of shops linked to a Google place appear to be Google's
                item["lat"] = item["lon"] = None
        if "flower-delivery-in-france" in item.get("image", ""):
            item["image"] = None
        if "%20" in item.get("facebook", ""):
            item["facebook"] = None  # A display name typed into the link field, not a page
        item["extras"]["website:orders"] = item["website"]
        for link in response.xpath('//link[@rel="alternate"][@hreflang!="fr"]'):
            item["extras"]["website:" + link.attrib["hreflang"]] = link.attrib["href"]
        delivery = LinkedDataParser.find_linked_data(response, "ShippingDeliveryTime")
        delivery_hours = LinkedDataParser.parse_opening_hours(
            {"openingHoursSpecification": delivery.get("businessDays")}
        ).as_opening_hours()
        item["extras"]["opening_hours:delivery"] = delivery_hours
        if item["opening_hours"].as_opening_hours() == delivery_hours == "Mo-Su 09:00-20:00":
            item["opening_hours"] = None  # Platform default, not the shop's hours
        apply_category(Categories.SHOP_FLORIST, item)
        yield item
