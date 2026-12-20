import re
from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider


class Frp2iFRSpider(JSONBlobSpider):
    name = "frp2i_fr"
    start_urls = [
        "https://www.frp2i.fr/wp-content/themes/frp2i/inc/searchEngine/traitement/revendeur.php"
        "?critere=a%3A1%3A%7Bs%3A7%3A%22critere%22%3Ba%3A1%3A%7Bi%3A0%3Ba%3A4%3A%7Bs%3A4%3A%22type%22%3Bs%3A8%3A%22postType%22%3Bs%3A15%3A%22valeurRecherche%22%3Ba%3A1%3A%7Bi%3A0%3Ba%3A2%3A%7Bi%3A0%3Bs%3A9%3A%22revendeur%22%3Bi%3A1%3Bs%3A10%3A%22Revendeurs%22%3B%7D%7Ds%3A17%3A%22intituleRecherche%22%3Bs%3A0%3A%22%22%3Bs%3A14%3A%22nomVariableGet%22%3Bs%3A2%3A%22pt%22%3B%7D%7D%7D"
        "&posts_per_page=500"
    ]
    locations_key = "annonces"
    # Réunion/Martinique/Saint Pierre et Miquelon stores need their own country codes;
    # let the reverse geocoder decide per store instead of assuming every item is "FR".
    skip_auto_cc_spider_name = True
    skip_auto_cc_domain = True
    # robots.txt only disallows /wp-admin/, which we don't need.
    custom_settings = {"ROBOTSTXT_OBEY": False}

    def pre_process_data(self, feature: dict) -> None:
        html = feature.get("html", "")
        if not html:
            return
        if m := re.search(r"&nbsp;([^<]+?)\s*\((\d{4,5})\)", html):
            feature["city"] = m.group(1).strip()
            feature["postcode"] = m.group(2)
        if m := re.search(r'fa-phone"></i>\s*([^<]+?)\s*<', html):
            feature["phone"] = m.group(1).strip()
        if m := re.search(r'href="(https://www\.frp2i\.fr/revendeur/[^"]+)"', html):
            feature["website"] = m.group(1)

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        if not feature.get("html"):
            return
        apply_category(Categories.SHOP_COMPUTER, item)
        yield item
