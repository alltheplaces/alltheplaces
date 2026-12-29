from locations.categories import Categories, Clothes, apply_category, apply_clothes
from locations.storefinders.rio_seo import RioSeoSpider


class GapCAPRUSSpider(RioSeoSpider):
    name = "gap_ca_pr_us"
    item_attributes = {"brand": "Gap", "brand_wikidata": "Q420822"}
    end_point = "https://www.gap.com/stores/maps"
    website_root = "https://www.gap.com/stores/"

    def post_process_feature(self, item, location):
        item["branch"] = item.pop("name")

        types = location["store_type"]
        if types == "Gap Factory Store":
            item["name"] = "Gap Factory"
        else:
            item["name"] = "Gap"
            if "GapBody" in types:
                apply_clothes([Clothes.UNDERWEAR], item)
            if "GapMaternity" in types:
                apply_clothes([Clothes.MATERNITY], item)
            if "babyGap" in types:
                apply_clothes([Clothes.BABY], item)
            if "GapKids" in types:
                apply_clothes([Clothes.CHILDREN], item)
        apply_category(Categories.SHOP_CLOTHES, item)
        yield item
