from locations.storefinders.manpower_partoo import ManpowerPartooSpider


class ManpowerCHSpider(ManpowerPartooSpider):
    name = "manpower_ch"
    sitemap_urls = ["https://standorte.manpower.ch/de/sitemap.xml"]
