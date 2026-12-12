from locations.storefinders.rio_seo import RioSeoSpider


class CosmoprofSpider(RioSeoSpider):
    name = "cosmoprof"
    item_attributes = {"brand": "CosmoProf", "brand_wikidata": "Q109570386"}
    end_point = "https://maps.cosmoprofbeauty.com"
    # Names are only "CosmoProf #<store number>".
    drop_attributes = {"name"}
