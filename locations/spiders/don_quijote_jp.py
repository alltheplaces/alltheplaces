import re
from urllib.parse import parse_qs, urlsplit

import scrapy

from locations.categories import Categories, apply_category
from locations.google_url import extract_google_position
from locations.hours import DAYS, OpeningHours
from locations.items import Feature


class DonQuijoteJPSpider(scrapy.Spider):
    name = "don_quijote_jp"
    # NSI registers two distinct brand strings under this Wikidata QID depending
    # on store format: the Japanese "ドン・キホーテ" name (used here as the
    # default for JP/Hawaii stores) and "Don Don Donki" for the SG/MY/GU
    # regional format (set explicitly per-item in parse_dondondonki_*).
    item_attributes = {"brand": "ドン・キホーテ", "brand_wikidata": "Q1185381"}
    start_urls = ["https://www.donki.com/store/shop_list.php?bsns=0"]

    # The store locator at donki.com/store/shop_list.php is shared by many
    # PPIH-group store formats, not just Don Quijote. These icon classes
    # (from the "shop__icon" span next to each store name) identify a
    # genuine Don Quijote / DON DON DONKI branded store, as opposed to
    # sibling brands such as Apita, Piago, Olympic, Picasso, Times, Big
    # Save, Tokyo Central, Marukai etc. which share the same locator.
    DONKI_ICONS = {"donki", "mega", "kirakiradonki", "soradonki", "michidonki", "ekidonki", "dondon"}

    # dondondonki.com regional sites which use a consistent, easily parsed
    # "STORE NAME" / "ADDRESS" / "BUSINESS HOURS" template. The hk/mo/tw/th
    # regional sites use bespoke templates that also list non-Don-Quijote
    # tenants (sushi counters etc.) and are not covered by this spider.
    DONDONDONKI_COUNTRIES = {"sg": "SG", "my": "MY", "gu": "GU"}

    # Other PPIH group brands in Japan that share the locator, by icon class.
    # Their store detail links point to each brand's own site.
    APITA = {"brand": "アピタ", "brand_wikidata": "Q55384637"}
    PIAGO = {"brand": "ピアゴ", "brand_wikidata": "Q91014434"}
    OTHER_JP_BRANDS = {
        "apita": (APITA, Categories.SHOP_SUPERMARKET),
        "apitapower": (APITA, Categories.SHOP_SUPERMARKET),
        "piago": (PIAGO, Categories.SHOP_SUPERMARKET),
        "piagolafoodscore": (PIAGO, Categories.SHOP_SUPERMARKET),
        "piagopower": (PIAGO, Categories.SHOP_SUPERMARKET),
        "powersuperpiago": (PIAGO, Categories.SHOP_SUPERMARKET),
        "olympic": ({"brand": "オリンピック", "brand_wikidata": "Q11292764"}, Categories.SHOP_SUPERMARKET),
        "toysrus": ({"brand": "トイザらス", "brand_wikidata": "Q89826762"}, Categories.SHOP_TOYS),
    }

    def parse(self, response):
        seen_country_urls = set()

        for store in response.xpath('//div[@class="shopList__store"]'):
            icon = (store.xpath('.//span[contains(@class,"shop__icon")]/@class').get() or "").replace(
                "shop__icon shop__icon--", ""
            )
            name = " ".join(
                store.xpath('.//h4[@class="shopList__storeName"]//span[contains(@class,"shop__name")]/text()')
                .get("")
                .split()
            )

            if (
                icon not in self.DONKI_ICONS
                and icon not in self.OTHER_JP_BRANDS
                and not (icon == "domise" and "ドンキ" in name)
            ):
                continue

            href = store.xpath('.//ul[@class="shopList__linkBtnArea"]//a/@href').get()
            if not href:
                continue
            url = response.urljoin(href)

            if icon in self.OTHER_JP_BRANDS:
                yield from self.parse_jp_store(store, name, url, *self.OTHER_JP_BRANDS[icon])
                continue

            if "dondondonki.com" in url:
                m = re.match(r"https?://www\.dondondonki\.com/([a-z]{2})/", url)
                if m and m.group(1) in self.DONDONDONKI_COUNTRIES and url not in seen_country_urls:
                    seen_country_urls.add(url)
                    yield scrapy.Request(
                        url,
                        callback=self.parse_dondondonki_country,
                        cb_kwargs={"country": self.DONDONDONKI_COUNTRIES[m.group(1)]},
                    )
                continue

            if "donquijotehawaii.com" in url:
                yield scrapy.Request(url, callback=self.parse_hawaii_store)
                continue

            if "shop_detail.php" in url:
                yield from self.parse_jp_store(store, name, url)

    def parse_jp_store(self, store, name, detail_url, brand=None, category=Categories.SHOP_VARIETY_STORE):
        shop_id = parse_qs(urlsplit(detail_url).query).get("shop_id", [None])[0]
        if not shop_id and not brand:
            return

        detail = store.xpath('.//dl[@class="shopList__shopDetail"]')

        addr_text = " ".join(
            " ".join(detail.xpath('.//dt[contains(text(),"住所")]/following-sibling::dd[1]//text()').getall()).split()
        )
        postcode = None
        if m := re.match(r"〒\s*(\d{3}-?\d{4})\s*(.*)", addr_text):
            postcode = m.group(1)
            addr_text = m.group(2).strip()

        phone = detail.xpath('.//dt[contains(text(),"TEL")]/following-sibling::dd[1]//text()').get()

        hours_text = " ".join(
            detail.xpath('.//dt[contains(text(),"営業時間")]/following-sibling::dd[1]//text()').getall()
        ).strip()
        closed_text = " ".join(
            detail.xpath('.//dt[contains(text(),"定休日")]/following-sibling::dd[1]//text()').getall()
        ).strip()

        item = Feature(
            ref=detail_url if brand else f"jp-{shop_id}",
            name=name,
            addr_full=addr_text,
            postcode=postcode,
            phone=phone,
            country="JP",
            website=detail_url,
        )
        self.apply_jp_hours(item, hours_text, closed_text)
        apply_category(category, item)
        if brand:
            item.update(brand)
            # Apita and Piago pages embed a Google Maps link with the store's lat,lon;
            # Olympic pages have none, and toysrus.co.jp answers 403.
            if "uny.co.jp" in detail_url:
                yield scrapy.Request(detail_url, callback=self.parse_jp_map, cb_kwargs={"item": item})
            else:
                yield item
            return
        yield scrapy.Request(
            f"https://www.donki.com/store/map.php?shop_id={shop_id}",
            callback=self.parse_jp_map,
            cb_kwargs={"item": item},
        )

    def parse_jp_map(self, response, item):
        extract_google_position(item, response)
        yield item

    @staticmethod
    def apply_jp_hours(item, hours_text, closed_text):
        # Only "なし" (no closed days, i.e. open every day of the week) is
        # reliably parseable. A handful of records have garbled/duplicated
        # closed-day text (a markup quirk on a few campus stores) which is
        # left unparsed rather than guessed at.
        if closed_text and closed_text != "なし":
            return

        oh = OpeningHours()
        if hours_text.startswith("24時間"):
            oh.add_days_range(DAYS, "00:00", "23:59")
        elif m := re.match(r"(\d{1,2}:\d{2})\s*～\s*(\d{1,2}:\d{2})", hours_text):
            oh.add_days_range(DAYS, m.group(1), m.group(2))
        else:
            return
        item["opening_hours"] = oh

    def parse_dondondonki_country(self, response, country):
        for li in response.xpath('//div[@id="storeinfoBox"]//li[@id]'):
            ref = li.xpath("./@id").get()

            name = " ".join(
                " ".join(
                    li.xpath('.//dt[contains(text(),"STORE NAME")]/following-sibling::dd[1]//text()').getall()
                ).split()
            )
            if not name:
                continue

            addr_full = " ".join(
                " ".join(
                    li.xpath('.//dt[contains(text(),"ADDRESS")]/following-sibling::dd[1]//text()').getall()
                ).split()
            )
            phone = li.xpath('.//dt[contains(text(),"PHONE NUMBER")]/following-sibling::dd[1]//text()').get()

            # No non-Google coordinate source exists for these stores (the
            # source site's only map link is a Google Maps short link); yield
            # without lat/lon rather than deriving them from it.
            item = Feature(
                ref=f"dondon-{country}-{ref}",
                name=name,
                brand="Don Don Donki",
                addr_full=addr_full,
                phone=phone,
                country=country,
                website=response.url,
            )
            apply_category(Categories.SHOP_VARIETY_STORE, item)
            yield item

    def parse_hawaii_store(self, response):
        item = Feature()
        item["ref"] = "hawaii-" + urlsplit(response.url).path.rstrip("/").rsplit("/", 1)[-1]
        item["name"] = response.xpath('normalize-space(//h1[@class="page-header"])').get()
        item["addr_full"] = " ".join(response.xpath('//div[@class="storeListAddress"]//text()').getall()).strip()
        item["addr_full"] = " ".join(item["addr_full"].split())
        item["phone"] = response.xpath('//div[@class="storeListPhone"]/a/@href').re_first(r"tel:(\+?\d+)")
        item["country"] = "US"
        item["website"] = response.url

        hours_text = " ".join(response.xpath('//div[@class="storeListStoreHours"]//text()').getall())
        if "24 hours" in hours_text.lower():
            oh = OpeningHours()
            oh.add_days_range(DAYS, "00:00", "23:59")
            item["opening_hours"] = oh

        # No non-Google coordinate source exists for these stores; yield
        # without lat/lon rather than deriving them from a Google Maps link.
        apply_category(Categories.SHOP_VARIETY_STORE, item)
        yield item
