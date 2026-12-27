"""Canonical Türkiye Yüzyılı Maarif Modeli (TYMM) code registry.

Any code used in pusula, questions, or openEnded scenarios MUST exist here.
"""

KB_CODES = {
    "KB1",
    *(f"KB2.{i}" for i in range(1, 21)),
    "KB3.1",
    "KB3.2",
    "KB3.3",
}

EGILIM_CODES = {
    *(f"E1.{i}" for i in range(1, 7)),
    *(f"E2.{i}" for i in range(1, 6)),
    *(f"E3.{i}" for i in range(1, 12)),
}

SDB_CODES = {
    "SDB1.1", "SDB1.2", "SDB1.3",
    "SDB2.1", "SDB2.2", "SDB2.3",
    "SDB3.1", "SDB3.2", "SDB3.3",
}

ALAN_CODES = {
    # Matematik Alan Becerileri
    "MAB1", "MAB2", "MAB3", "MAB4", "MAB5",
    # Fen Bilimleri Alan Becerileri
    *(f"FBAB{i}" for i in range(1, 14)),
    # Sosyal Bilimler / Türkçe
    "SBAB", "TAB1", "TAB2", "TAB3", "TAB4",
    "T.D", "T.O", "T.K", "T.Y",
}

EDE_VALUES = {
    "Adalet", "Saygı", "Sorumluluk",
    "Aile Bütünlüğü", "Çalışkanlık", "Dostluk", "Duyarlılık",
    "Dürüstlük", "Estetik", "Mahremiyet", "Merhamet",
    "Mütevazılık", "Özgürlük", "Sabır", "Sağlıklı Yaşam",
    "Sevgi", "Tasarruf", "Temizlik", "Vatanseverlik", "Yardımseverlik",
}

OKURYAZARLIK_CODES = {
    "OB1", "OB2", "OB3", "OB4", "OB5", "OB6", "OB7", "OB8", "OB9",
    "Bilgi Okuryazarlığı",
    "Dijital Okuryazarlık",
    "Finansal Okuryazarlık",
    "Görsel Okuryazarlık",
    "Kültür Okuryazarlığı",
    "Vatandaşlık Okuryazarlığı",
    "Veri Okuryazarlığı",
    "Sürdürülebilirlik Okuryazarlığı",
    "Sanat Okuryazarlığı",
}

ALL_CODE_TOKENS = KB_CODES | EGILIM_CODES | SDB_CODES | ALAN_CODES | OKURYAZARLIK_CODES | EDE_VALUES

assert len(KB_CODES) == 24
assert len(EGILIM_CODES) == 22
assert len(SDB_CODES) == 9
assert len(EDE_VALUES) == 20
