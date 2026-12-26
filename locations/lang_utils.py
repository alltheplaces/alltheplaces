import re
import unicodedata

_KATAKANA = (
    "ァアィイゥウェエォオカガキギクグケゲコゴサザシジスズセゼソゾタダチヂッツヅテデトド"
    "ナニヌネノハバパヒビピフブプヘベペホボポマミムメモャヤュユョヨラリルレロヮワヰヱヲンヴヵヶー"
)
_HIRAGANA = (
    "ぁあぃいぅうぇえぉおかがきぎくぐけげこごさざしじすずせぜそぞただちぢっつづてでとど"
    "なにぬねのはばぱひびぴふぶぷへべぺほぼぽまみむめもゃやゅゆょよらりるれろゎわゐゑをんゔゕゖー"
)
_KATAKANA_TO_HIRAGANA = str.maketrans(_KATAKANA, _HIRAGANA)
_HALFWIDTH_KATAKANA = re.compile(r"[\uff65-\uff9f]+")


def katakana_to_hiragana(text: str) -> str:
    """
    Convert a katakana string to hiragana for OSM's "ja-Hira" tag.
    """
    return _HALFWIDTH_KATAKANA.sub(lambda match: unicodedata.normalize("NFKC", match.group(0)), text).translate(
        _KATAKANA_TO_HIRAGANA
    )
