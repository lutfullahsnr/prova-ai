"""Analyzer (Yargıç) Ajanı.

Kullanıcının her mesajını; üslup, ikna taktiği, karşılanan kriterler ve
tetiklenen kırmızı çizgiler açısından değerlendirir ve *kesin bir JSON şeması*
döndürür. Puanları kendisi uygulamaz — öneri olarak State Engine'e verir.
"""
from __future__ import annotations

import json
import logging
import random
import re

from ..models import AnalyzerResult, Senaryo, Session
from ..services.llm_client import LLMClient, format_transcript
from ..state_engine import detect_criteria, detect_red_lines, fold, is_aggressive, missing_criteria

log = logging.getLogger("prova.analyzer")

USLUPLAR = ["saygılı", "samimi", "mantıklı", "nötr", "yalvaran", "pasif-agresif", "agresif", "kaçamak"]
TAKTIKLER = ["veri/plan sunma", "empati kurma", "taviz/pazarlık", "duygusal çağrı", "sosyal kanıt",
             "suçlama", "tehdit/ültimatom", "belirsiz talep", "soru sorma", "tekrar"]

# Listede olmayan değerler için eşanlamlı eşleme (katlanmış ASCII anahtar → geçerli değer)
_USLUP_ESANLAM = {
    "kibar": "saygılı", "nazik": "saygılı", "resmi": "saygılı", "sakin": "saygılı", "olumlu": "saygılı",
    "empatik": "samimi", "sicak": "samimi", "duygusal": "samimi", "icten": "samimi", "ozur dileyen": "samimi",
    "mantiksal": "mantıklı", "rasyonel": "mantıklı", "ikna edici": "mantıklı", "net": "mantıklı", "kararli": "mantıklı",
    "notr": "nötr", "belirsiz": "nötr", "kisa": "nötr",
    "rica eden": "yalvaran", "cekingen": "yalvaran", "alayci": "pasif-agresif", "imali": "pasif-agresif",
    "sert": "agresif", "kaba": "agresif", "saldirgan": "agresif", "tehditkar": "agresif", "suclayici": "agresif",
    "hakaret": "agresif", "savunmaci": "kaçamak", "geçistiren": "kaçamak", "gecistiren": "kaçamak", "umursamaz": "kaçamak",
}
_TAKTIK_ESANLAM = {
    "veri": "veri/plan sunma", "plan": "veri/plan sunma", "kanit": "veri/plan sunma", "bilgi": "veri/plan sunma",
    "somut": "veri/plan sunma", "telafi": "veri/plan sunma", "prosedur": "veri/plan sunma", "hak": "veri/plan sunma",
    "empati": "empati kurma", "ozur": "empati kurma", "sorumluluk": "empati kurma", "anlayis": "empati kurma",
    "taviz": "taviz/pazarlik", "pazarlik": "taviz/pazarlık", "uzlasma": "taviz/pazarlık", "teklif": "taviz/pazarlık",
    "duygu": "duygusal çağrı", "yalvar": "duygusal çağrı", "ozlem": "duygusal çağrı",
    "sosyal": "sosyal kanıt", "herkes": "sosyal kanıt", "kiyas": "sosyal kanıt",
    "sucla": "suçlama", "hakaret": "suçlama", "kucumse": "suçlama", "onemsiz": "suçlama", "karsi sucla": "suçlama",
    "tehdit": "tehdit/ültimatom", "ultimatom": "tehdit/ültimatom", "sikayet": "tehdit/ültimatom",
    "soru": "soru sorma", "sor": "soru sorma", "netlestir": "soru sorma",
    "tekrar": "tekrar", "belirsiz": "belirsiz talep", "gecistir": "belirsiz talep", "kacama": "belirsiz talep",
}


def _normalize(value: str, allowed, synonyms, default: str) -> str:
    """LLM'in serbest değerini en yakın geçerli etikete çevirir."""
    from difflib import get_close_matches
    f = fold(value).replace("_", " ").replace("-", " ").strip()
    if not f:
        return default
    folded = {fold(a).replace("-", " "): a for a in allowed}
    if f in folded:
        return folded[f]
    for key in sorted(synonyms, key=len, reverse=True):
        if key in f:
            target = synonyms[key]
            return next((a for a in allowed if fold(a) == fold(target)), default)
    close = get_close_matches(f, list(folded), n=1, cutoff=0.75)
    return folded[close[0]] if close else default


def normalize_labels(res: AnalyzerResult) -> AnalyzerResult:
    res.uslup = _normalize(res.uslup, USLUPLAR, _USLUP_ESANLAM, "nötr")
    res.taktik = _normalize(res.taktik, TAKTIKLER, _TAKTIK_ESANLAM, "belirsiz talep")
    return res


SYSTEM = """Sen "Prova" adlı zor konuşma simülatörünün YARGIÇ (Analyzer) ajanısın.
Görevin: kullanıcının SON mesajını, rol yapılan karakterin bakış açısından tarafsız ve tutarlı biçimde puanlamak.
Karakter gibi konuşmazsın; sadece analiz edersin. Çıktın SADECE tek bir JSON nesnesidir, başka hiçbir metin yazma.

JSON ŞEMASI (tüm alanlar zorunlu):
{
  "uslup": string,                     // şunlardan biri: %(usluplar)s
  "taktik": string,                    // şunlardan biri: %(taktikler)s
  "ikna_delta": integer,               // -10 ile 20 arası
  "sabir_delta": integer,              // -20 ile 5 arası
  "tetiklenen_kirmizi_cizgiler": [string],  // SADECE verilen kırmızı çizgi ID'leri
  "karsilanan_kriterler": [string],         // SADECE verilen kriter ID'leri
  "gerekce": string,                   // 1-2 cümle, puanlamanın nedeni (Türkçe)
  "ic_ses": string                     // KARAKTERİN (kullanıcının DEĞİL) iç sesi: onun ağzından, 1. tekil şahıs, 1 cümle
}

PUANLAMA KURALLARI:
- ikna_delta +8..+15: mesaj HENÜZ karşılanmamış bir kriteri SOMUT detayla (rakam, yer, tarih, plan) karşılıyorsa.
  (Not: kriter ilk kez karşılandığında durum motoru ayrıca sabit bir ilerleme bonusu ekler; sen yalnızca mesajın kalitesini puanla.)
- ikna_delta +8..+20: TÜM kriterler zaten karşılanmışsa ve mesaj saygılı, güven veren bir kapanış, söz,
  taviz veya karşı tarafın son endişesine net bir cevapsa. Bu aşamada iyi bir kapanışı cömert puanla.
- ikna_delta +1..+6: saygılı, mantıklı ama genel bir mesaj ya da empati/taviz içeriyorsa.
- ikna_delta 0 veya negatif: belirsiz, tekrar eden, yalvaran veya manipülatif mesaj.
- sabir_delta 0..+5: kısa, öz, saygılı mesaj. -3..-8: uzun, dağınık, tekrar, yalvarma. -12..-20: kırmızı çizgi.
- karsilanan_kriterler: konuyu sadece anmak yetmez; o kriteri gerçekten ve somut olarak ele almalı.
- Kırmızı çizgi ihlalinde ikna_delta pozitif olamaz.
- Zaten karşılanmış bir kriteri YENİ detayla derinleştirmek tekrar değildir (+3..+8); birebir aynı cümleyi yinelemek tekrardır."""


def build_prompt(scenario: Senaryo, session: Session, text: str) -> str:
    kriterler = "\n".join(f"- {k.id}: {k.etiket} — {k.aciklama}" for k in scenario.zorunlu_kriterler)
    kirmizi = "\n".join(
        f"- {r.id}: {r.etiket} — {r.aciklama}"
        + ("" if r.gecerli_tur_sayisi is None else
           f" [YALNIZCA ilk {r.gecerli_tur_sayisi} turda ihlal; şu an tur {session.tur + 1}"
           + (" → ARTIK İHLAL DEĞİL, meşru sınır sayılır]" if not r.aktif(session.tur) else "]"))
        for r in scenario.kirmizi_cizgiler)
    met = ", ".join(session.karsilanan_kriterler) or "yok"
    eksik = ", ".join(missing_criteria(scenario, session.karsilanan_kriterler)) or "YOK — tüm kriterler karşılandı, kapanış aşaması"
    return f"""SENARYO: {scenario.baslik} — {scenario.alt_baslik}
Kullanıcının hedefi: {scenario.hedef}
Karakter: {scenario.karakter_adi} ({scenario.karakter_rolu})
Karakter profili: {scenario.karakter_profili}

ZORUNLU KRİTERLER (ID: açıklama):
{kriterler}

KIRMIZI ÇİZGİLER (ID: açıklama):
{kirmizi}

MEVCUT DURUM: tur {session.tur + 1}/{scenario.max_tur}, ikna {session.ikna}/100, sabır {session.sabir}/100
Daha önce karşılanan kriterler: {met}
Henüz karşılanmayan kriterler: {eksik}

KONUŞMA GEÇMİŞİ:
{format_transcript(session.gecmis, scenario.karakter_adi)}

KULLANICININ YENİ MESAJI:
\"\"\"{text}\"\"\"

NOT: "ic_ses" alanı {scenario.karakter_adi}'nin kafasından geçen düşüncedir: HER ZAMAN onun ağzından,
1. tekil şahıs; kullanıcının mesajını yeniden anlatma ve kullanıcının ağzından ("hatamı kabul ettim", "planımı anlattım")
ASLA yazma. Kullanıcıdan 3. şahıs/"o" diye bahset. Doğru örnek: "Hmm, parayı düşünmüş... ama nerede kalacaklar?"
"uslup" ve "taktik" alanlarına YALNIZCA listedeki değerlerden birini aynen yaz.

Yukarıdaki şemaya uygun JSON'u döndür."""


def analyze(llm: LLMClient, scenario: Senaryo, session: Session, text: str) -> AnalyzerResult:
    if llm.is_mock:
        return mock_analyze(scenario, session, text)
    system = SYSTEM % {"usluplar": ", ".join(USLUPLAR), "taktikler": ", ".join(TAKTIKLER)}
    try:
        res = llm.chat_json(system, build_prompt(scenario, session, text),
                            validate=AnalyzerResult.model_validate, retries=2, temperature=0.2,
                            max_tokens=600)
        res.kaynak = "llm"
        return normalize_labels(res)
    except Exception as e:  # güvenli geri dönüş
        log.error("Analyzer LLM başarısız, kural tabanlı analize düşülüyor: %s", e)
        res = mock_analyze(scenario, session, text)
        res.kaynak = "fallback"
        res.gerekce = "[Yedek analiz] " + res.gerekce
        return res


# ---------------------------------------------------------------------------
# Kural tabanlı (mock / fallback) analiz
# ---------------------------------------------------------------------------
_KIBAR = ["lutfen", "tesekkur", "sagol", "hakli", "anliyorum", "anlarim", "endise", "merak etme",
          "soz veriyorum", "saygi", "rica", "izninle", "musaadenle", "sizi anliyorum", "seni anliyorum"]
_YALVARMA = ["n'olur", "ne olur", "nolur", "yalvar", "lutfen lutfen", "ne olursun", "kurban olayim"]
_TAVIZ = ["karsilig", "yarisini", "ben de", "taviz", "teklif", "orta yol", "anlasalim", "sart", "kosul",
          "istersen", "her aksam", "garanti"]
_SORU = ["ne dersin", "ne dusunuyorsun", "ne dersiniz", "sizce", "sence", "nasil olur"]


def _any(f: str, kws) -> bool:
    return any(k in f for k in kws)


def mock_analyze(scenario: Senaryo, session: Session, text: str) -> AnalyzerResult:
    rnd = random.Random(f"{session.id}-{session.tur}-{text}")
    f = fold(text)
    words = len(f.split())
    red = detect_red_lines(scenario, text, session.tur)
    crit = detect_criteria(scenario, text)
    new = [c for c in crit if c not in session.karsilanan_kriterler]
    numbers = bool(re.search(r"\d", text))
    kibar, yalvar = _any(f, _KIBAR), _any(f, _YALVARMA)
    taviz, soru = _any(f, _TAVIZ), _any(f, _SORU) or text.strip().endswith("?")

    di, ds = 0, -2  # her tur biraz sabır yer (zaman baskısı)
    nedenler = []
    if new:
        di += 6 + 3 * (len(new) - 1) + (3 if numbers else 0)
        nedenler.append("yeni kriter(ler) somut biçimde ele alındı: "
                        + ", ".join(scenario.kriter(c).etiket for c in new))
    elif crit:
        di += 4 if numbers else 2
        nedenler.append("daha önce konuşulan konular ek detayla pekiştirildi" if numbers
                        else "daha önce konuşulan konular tekrarlandı")
    hepsi = not missing_criteria(scenario, session.karsilanan_kriterler + new)
    if hepsi and not red and not new:
        di += 8
        nedenler.append("tüm temel endişeler giderilmiş durumda, karakter yumuşuyor")
    if kibar:
        di += 4; ds += 3
        nedenler.append("saygılı ve empatik dil")
    if taviz:
        di += 3
        nedenler.append("taviz/pazarlık önerisi")
    if soru and not red:
        di += 1
    if yalvar:
        di -= 2; ds -= 4
        nedenler.append("yalvarma güveni azaltıyor")
    if words < 4 and not crit:
        di -= 2; ds -= 4
        nedenler.append("mesaj çok kısa ve içeriksiz")
    if words > 70:
        ds -= 4
        nedenler.append("mesaj çok uzun ve dağınık")
    if not crit and not kibar and not taviz and words >= 4:
        nedenler.append("genel ve somut olmayan bir talep")
    if red:
        di = min(di, 0) - 6
        ds = min(ds, 0) - 14
        nedenler.insert(0, "kırmızı çizgi ihlali: " + ", ".join(scenario.kirmizi(r).etiket for r in red))

    # Üslup / taktik sınıflandırması
    if red and (is_aggressive(text) or scenario.agresyon_cizgisi in red):
        uslup = "agresif"
    elif red:
        uslup = "pasif-agresif"
    elif yalvar:
        uslup = "yalvaran"
    elif kibar:
        uslup = "saygılı"
    elif crit:
        uslup = "mantıklı"
    else:
        uslup = "nötr"

    if red:
        rid = red[0]
        taktik = (scenario.kirmizi(rid).taktik or
                  ("sosyal kanıt" if "herkes" in rid else "tehdit/ültimatom" if "tehdit" in rid else "suçlama"))
    elif crit and numbers:
        taktik = "veri/plan sunma"
    elif taviz:
        taktik = "taviz/pazarlık"
    elif kibar:
        taktik = "empati kurma"
    elif yalvar:
        taktik = "duygusal çağrı"
    elif soru:
        taktik = "soru sorma"
    else:
        taktik = "belirsiz talep"

    # İç ses
    m = scenario.mock
    eksik = [scenario.kriter(k).etiket.lower() for k in missing_criteria(scenario, session.karsilanan_kriterler + new)]
    if red and m.ic_ses_kirmizi:
        ic = rnd.choice(m.ic_ses_kirmizi)
    elif new and m.ic_ses_olumlu:
        ic = rnd.choice(m.ic_ses_olumlu).format(kriter=scenario.kriter(new[0]).etiket.lower())
    elif eksik and m.ic_ses_notr:
        ic = rnd.choice(m.ic_ses_notr).format(eksik=eksik[0])
    else:
        ic = "Hmm... Fena gitmiyor aslında."

    gerekce = ("; ".join(nedenler) + ".") if nedenler else "Belirgin bir olumlu ya da olumsuz sinyal yok."
    gerekce = gerekce[0].upper() + gerekce[1:]
    return AnalyzerResult(
        uslup=uslup, taktik=taktik, ikna_delta=di, sabir_delta=ds,
        tetiklenen_kirmizi_cizgiler=red, karsilanan_kriterler=crit,
        gerekce=gerekce, ic_ses=ic, kaynak="mock",
    )


def schema_example() -> str:
    """README / sunum için örnek JSON."""
    return json.dumps(AnalyzerResult().model_dump(exclude={"kaynak"}), ensure_ascii=False, indent=2)
