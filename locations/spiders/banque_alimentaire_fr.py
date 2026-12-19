import json

from scrapy import Spider
from scrapy.selector import Selector

from locations.categories import Categories, apply_category
from locations.items import Feature


class BanqueAlimentaireFRSpider(Spider):
    name = "banque_alimentaire_fr"
    item_attributes = {"brand": "Banque Alimentaire", "brand_wikidata": "Q132472543"}
    start_urls = ["https://www.banquealimentaire.org/reseau"]
    # Guadeloupe/Martinique/Réunion locations need their own country code; let the
    # reverse geocoder decide per location instead of assuming every item is "FR".
    skip_auto_cc_spider_name = True

    def parse(self, response):
        drupal_settings = json.loads(response.css('script[data-drupal-selector="drupal-settings-json"]::text').get())
        for ref, poi in drupal_settings["food_banks"].items():
            sel = Selector(text=poi["markup"])
            name = sel.css("h2 span.field--name-title::text").get()
            if not name.lower().startswith("banque alimentaire"):
                continue
            item = Feature(
                ref=ref,
                name=name.split(" - ")[0],
                lat=poi["lat"] or None,
                lon=poi["lon"] or None,
                addr_full=sel.css("div.address span::text").get(),
                phone=sel.css("div.field--name-field-antenna-phone div.field__item::text").get(),
                email=sel.css("div.field--name-field-antenna-email div.field__item::text").get(),
                website=sel.css("h2 a::attr(href)").get(),
            )
            if not poi["lat"]:
                item["country"] = "FR"
            apply_category(Categories.SOCIAL_FACILITY_FOOD_BANK, item)
            yield item
