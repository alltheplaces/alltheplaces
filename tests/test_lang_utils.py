from locations.lang_utils import katakana_to_hiragana


def test_katakana_to_hiragana():
    assert katakana_to_hiragana("カシワエキニシグチ") == "かしわえきにしぐち"
    assert katakana_to_hiragana("ｶｼﾜｴｷﾆｼｸﾞﾁ") == "かしわえきにしぐち"
    assert katakana_to_hiragana("ｶﾞｷﾞｸﾞｹﾞｺﾞ") == "がぎぐげご"
    assert katakana_to_hiragana("ﾊﾟ") == "ぱ"
    assert katakana_to_hiragana("ｳﾞ") == "ゔ"
    assert katakana_to_hiragana("ｳｴｼﾏｺｰﾋｰ") == "うえしまこーひー"
    assert katakana_to_hiragana("ABC１２３　カシワ") == "ABC１２３　かしわ"
    assert katakana_to_hiragana("チバケン") == "ちばけん"
