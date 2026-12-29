from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, Extras, PaymentMethods, apply_category, apply_yes_no
from locations.items import Feature, SocialMedia, set_social_media
from locations.linked_data_parser import LinkedDataParser
from locations.structured_data_spider import StructuredDataSpider

PAYMENT_METHODS = [
    PaymentMethods.AMERICAN_EXPRESS,
    PaymentMethods.AMERICAN_EXPRESS_CONTACTLESS,
    PaymentMethods.APPLE_PAY,
    PaymentMethods.CARDS,
    PaymentMethods.CASH,
    PaymentMethods.CONTACTLESS,
    PaymentMethods.CREDIT_CARDS,
    PaymentMethods.DEBIT_CARDS,
    PaymentMethods.GOOGLE_PAY,
    PaymentMethods.MASTER_CARD,
    PaymentMethods.MASTER_CARD_CONTACTLESS,
    PaymentMethods.MASTER_CARD_DEBIT,
    PaymentMethods.VISA,
    PaymentMethods.VISA_CONTACTLESS,
    PaymentMethods.VISA_DEBIT,
    PaymentMethods.VISA_ELECTRON,
]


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
        for link in ld_data.get("sameAs", []):
            if "instagram.com" in link:
                set_social_media(item, SocialMedia.INSTAGRAM, link)
            elif "place_id:" in link:
                item["extras"]["ref:google:place_id"] = link.split("place_id:")[1]
        item["extras"]["website:orders"] = item["website"]
        for link in response.xpath('//link[@rel="alternate"][@hreflang!="fr"]'):
            item["extras"]["website:" + link.attrib["hreflang"]] = link.attrib["href"]
        item["extras"]["description"] = ld_data["description"]
        if rating := ld_data.get("aggregateRating"):
            item["extras"]["rating"] = str(rating["ratingValue"])
        delivery = LinkedDataParser.find_linked_data(response, "ShippingDeliveryTime")
        item["extras"]["opening_hours:delivery"] = LinkedDataParser.parse_opening_hours(
            {"openingHoursSpecification": delivery.get("businessDays")}
        ).as_opening_hours()
        apply_category(Categories.SHOP_FLORIST, item)
        apply_yes_no(Extras.DELIVERY, item, True)
        apply_yes_no(Extras.TAKEAWAY, item, True)
        for payment_method in PAYMENT_METHODS:
            apply_yes_no(payment_method, item, True)
        yield item
