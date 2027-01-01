from typing import Iterable

from scrapy.http import Response
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.hours import DAYS_FR, OpeningHours, sanitise_day
from locations.items import Feature, SocialMedia, set_social_media


class Frp2iFRSpider(SitemapSpider):
    name = "frp2i_fr"
    sitemap_urls = ["https://frp2i.fr/revendeur-sitemap.xml"]
    sitemap_rules = [(r"/revendeur/[^/]+/$", "parse")]

    def parse(self, response: Response) -> Iterable[Feature]:
        item = Feature(
            ref=response.xpath("//body/@class").re_first(r"postid-(\d+)"),
            name=response.xpath('//h1[contains(@class, "hero__title")]/text()').get(),
            addr_full=response.xpath('//div[strong="Adresse"]/text()').get(),
            phone=response.xpath('//div[strong="Téléphone"]/a/text()').get(),
        )

        if website := response.xpath('//a[i[contains(@class, "fa-globe")]][contains(@href, ".")]/@href').get():
            for service in SocialMedia:
                if f"{service.value}.com" in website:
                    set_social_media(item, service, website)
                    break
            else:
                item["website"] = website

        coords = response.xpath('//script[contains(., "latVal")]/text()')
        item["lat"] = coords.re_first(r"latVal = ([-\d.]+)")
        item["lon"] = coords.re_first(r"lngVal = ([-\d.]+)")

        oh = OpeningHours()
        for row in response.xpath('//div[@id="allhoraires"]//tr[td]'):
            day_fr = row.xpath("normalize-space(th)").get().rstrip(" :")
            cells = [cell.replace("h", ":") for cell in row.xpath("td/text()").getall()]
            if all("ferm" in cell for cell in cells):
                oh.set_closed(sanitise_day(day_fr, DAYS_FR))
            elif not cells[0].endswith("-00:00"):  # mornings "ending" at midnight are typos
                # Continuous days are split across the two cells: "09:00-" and "-18:30"
                times = " ".join(cell for cell in cells if "ferm" not in cell).replace("- -", "-")
                oh.add_ranges_from_string(f"{day_fr} {times}", DAYS_FR)
        if oh.day_hours:  # all days "fermé" is an unfilled default on the site
            item["opening_hours"] = oh

        if response.xpath('//span[contains(@class, "frp2i-single-pill")][contains(., "Boutique physique")]'):
            apply_category(Categories.SHOP_COMPUTER, item)
        else:  # "Bureaux": service providers without a shop
            apply_category(Categories.OFFICE_IT, item)
        # Only the store's own "Nos spécialités" pictograms; the affiliate carousel lists other businesses.
        pictos = response.xpath('//div[contains(@class, "frp2i-single-pictos")]//img/@src').re(
            r"Pictogramme_(?:Blanc_)?(\w+)\.png"
        )
        if "Depannage" in pictos:
            apply_category({"computer:repair": "yes"}, item)

        yield item
