"""Deterministik Durum Makinesi (State Engine).

LLM'in (Yargıç ajanın) önerdiği puan değişimleri burada *kurallarla* denetlenir.
LLM ne derse desin; sınırlar, kırmızı çizgi cezaları, gizli kilitler ve bitiş
koşulları tamamen deterministiktir ve tekrarlanabilir.

Durumlar:  ACTIVE ──(ikna ≥ eşik)──▶ SUCCESS
              │ ──(sabır ≤ 0)─────▶ FAIL
              └ ──(tur ≥ max_tur)─▶ TIMEOUT
"""
from __future__ import annotations

import re
from difflib import SequenceMatcher
from typing import Dict, List, Tuple

from .models import AnalyzerResult, Durum, DURUM_ETIKET, MotorSonucu, Senaryo, Session, Turn

# LLM delta sınırları (spesifikasyon)
IKNA_DELTA_MIN, IKNA_DELTA_MAX = -10, 20
SABIR_DELTA_MIN, SABIR_DELTA_MAX = -20, 5
# Motorun kendi cezalarıyla birlikte bir turda ulaşılabilecek mutlak alt sınır
SABIR_TUR_TABANI = -40

TEKRAR_ESIGI = 0.90         # yalnızca neredeyse birebir aynı mesaj "tekrar" sayılır
TEKRAR_UZUNLUK_ORANI = 1.25 # belirgin şekilde uzayan (detaylandırılan) mesaj tekrar değildir
DUSUK_SABIR_ESIGI = 30      # bu sabrın altında karakter iyi argümanı yarım duyar
TEKRAR_IHLAL_CEZASI = 5

_TR = str.maketrans("çğıöşüâîû", "cgiosuaiu")


# ---------------------------------------------------------------------------
# Metin yardımcıları
# ---------------------------------------------------------------------------
def fold(text: str) -> str:
    """Türkçe-duyarlı küçük harf + ASCII katlama: 'BÜTÇE' -> 'butce'."""
    t = text.replace("İ", "i").replace("I", "ı").lower().translate(_TR)
    return re.sub(r"\s+", " ", t).strip()


def _hit(folded: str, keywords: List[str]) -> bool:
    for kw in keywords:
        if re.search(r"(?<![a-z0-9])" + re.escape(kw), folded):
            return True
    return False


def is_aggressive(raw: str) -> bool:
    """Bağırma tespiti: '!!!' ya da çoğunlukla BÜYÜK HARF."""
    if "!!!" in raw:
        return True
    letters = [c for c in raw if c.isalpha()]
    if len(letters) >= 8:
        upper = sum(1 for c in letters if c.isupper())
        return upper / len(letters) > 0.7
    return False


def detect_red_lines(scenario: Senaryo, text: str, tamamlanan_tur: int = 0) -> List[str]:
    f = fold(text)
    hits = [r.id for r in scenario.kirmizi_cizgiler if r.aktif(tamamlanan_tur) and _hit(f, r.anahtarlar)]
    if scenario.agresyon_cizgisi and is_aggressive(text) and scenario.agresyon_cizgisi not in hits:
        hits.append(scenario.agresyon_cizgisi)
    return hits


def detect_criteria(scenario: Senaryo, text: str) -> List[str]:
    f = fold(text)
    return [k.id for k in scenario.zorunlu_kriterler if _hit(f, k.anahtarlar)]


def is_repeat(text: str, previous: List[str]) -> bool:
    """Gerçek tekrar tespiti: aynı/neredeyse aynı cümle. Detaylandırma cezalandırılmaz."""
    now = fold(text)
    if not now:
        return False
    for p in previous:
        if not p:
            continue
        if now == p:
            return True
        if len(now) > len(p) * TEKRAR_UZUNLUK_ORANI:  # yeni bilgi eklenmiş
            continue
        if SequenceMatcher(None, now, p).ratio() >= TEKRAR_ESIGI:
            return True
    return False


def clamp(v: int, lo: int, hi: int) -> int:
    return max(lo, min(hi, int(v)))


# ---------------------------------------------------------------------------
# Durum sorguları
# ---------------------------------------------------------------------------
def mood(sabir: int) -> Tuple[str, str]:
    if sabir > 60:
        return "dinliyor", "Mesafeli · Dinliyor"
    if sabir >= DUSUK_SABIR_ESIGI:
        return "supheci", "Şüpheci · Sert"
    return "sinirli", "Sinirli · Sabırsız"


def ikna_cap(scenario: Senaryo, met: List[str]) -> Tuple[int, List[str]]:
    """Karşılanmamış kriterlerin kilitlerine göre geçerli ikna tavanı."""
    cap, reasons = 100, []
    for k in scenario.kilitler:
        if k.kriter_id not in met and k.ikna_tavani < cap:
            cap = k.ikna_tavani
            reasons = [k.aciklama]
    return cap, reasons


def missing_criteria(scenario: Senaryo, met: List[str]) -> List[str]:
    return [k.id for k in scenario.zorunlu_kriterler if k.id not in met]


def snapshot(session: Session, scenario: Senaryo) -> Dict:
    cap, _ = ikna_cap(scenario, session.karsilanan_kriterler)
    mkey, mlabel = mood(session.sabir)
    return {
        "ikna": session.ikna,
        "sabir": session.sabir,
        "tur": session.tur,
        "max_tur": scenario.max_tur,
        "durum": session.durum.value,
        "durum_etiket": DURUM_ETIKET[session.durum],
        "ikna_tavani": cap,
        "basari_esigi": scenario.basari_esigi,
        "karsilanan_kriterler": list(session.karsilanan_kriterler),
        "kirmizi_sayaci": dict(session.kirmizi_sayaci),
        "ruh_hali": mkey,
        "ruh_hali_etiket": mlabel,
    }


# ---------------------------------------------------------------------------
# Çekirdek: bir turu uygula
# ---------------------------------------------------------------------------
def apply_turn(session: Session, scenario: Senaryo, analysis: AnalyzerResult, user_text: str) -> MotorSonucu:
    """Yargıç çıktısını kurallardan geçirip oturum durumunu günceller (yan etkili)."""
    logs: List[str] = []
    raw_i, raw_s = analysis.ikna_delta, analysis.sabir_delta

    # 1) Clamp
    di = clamp(raw_i, IKNA_DELTA_MIN, IKNA_DELTA_MAX)
    ds = clamp(raw_s, SABIR_DELTA_MIN, SABIR_DELTA_MAX)
    changed = [f"{ad} {r:+d}→{v:+d}" for ad, r, v in (("ikna", raw_i, di), ("sabır", raw_s, ds)) if r != v]
    if changed:
        logs.append(f"Clamp: Yargıç deltası izin verilen aralığa çekildi ({', '.join(changed)}).")

    # 2) Şema temizliği: bilinmeyen ID'ler atılır
    valid_k = {k.id for k in scenario.zorunlu_kriterler}
    valid_r = {r.id for r in scenario.kirmizi_cizgiler}
    llm_k = [k for k in dict.fromkeys(analysis.karsilanan_kriterler) if k in valid_k]
    llm_r = [r for r in dict.fromkeys(analysis.tetiklenen_kirmizi_cizgiler) if r in valid_r]
    dropped = [x for x in analysis.karsilanan_kriterler + analysis.tetiklenen_kirmizi_cizgiler
               if x not in valid_k and x not in valid_r]
    if dropped:
        logs.append(f"Şema: tanımsız ID'ler yok sayıldı ({', '.join(dropped[:3])}).")

    # 3) Hibrit kırmızı çizgi tespiti (kural tabanlı güvenlik ağı)
    # Süreli kırmızı çizgiler (örn. yalnızca ilk turlarda geçerli tehdit) süresi dolunca ihlal sayılmaz
    expired = [r for r in llm_r if not scenario.kirmizi(r).aktif(session.tur)]
    if expired:
        llm_r = [r for r in llm_r if r not in expired]
        logs.append("Süreli kural: " + ", ".join(scenario.kirmizi(r).etiket for r in expired)
                    + " artık ihlal değil, meşru bir sınır olarak değerlendirildi.")
    kw_r = detect_red_lines(scenario, user_text, session.tur)
    extra = [r for r in kw_r if r not in llm_r]
    if extra and analysis.kaynak == "llm":
        logs.append("Güvenlik ağı: kural motoru ek kırmızı çizgi yakaladı → "
                    + ", ".join(scenario.kirmizi(r).etiket for r in extra))
    red = llm_r + extra

    new_k = [k for k in llm_k if k not in session.karsilanan_kriterler]

    # 4) Kırmızı çizgi cezası (taban ceza + ikna artışı iptali + tekrar cezası)
    if red:
        penalty = max(scenario.kirmizi(r).sabir_cezasi for r in red) + 5 * (len(red) - 1)
        if ds > -penalty:
            logs.append(f"Kırmızı çizgi: sabır cezası en az -{penalty} olarak uygulandı.")
            ds = -penalty
        if di > 0:
            logs.append(f"Kırmızı çizgi: ikna artışı ({di:+d}) iptal edildi.")
            di = 0
        for r in red:
            if session.kirmizi_sayaci.get(r, 0) > 0:
                ds -= TEKRAR_IHLAL_CEZASI
                logs.append(f"Tekrarlayan ihlal ({scenario.kirmizi(r).etiket}): ek -{TEKRAR_IHLAL_CEZASI} sabır.")
        if new_k:
            logs.append("Kriter karşılandı ama aynı mesajda kırmızı çizgi var → ilerleme bonusu verilmedi.")

    # 5) Tekrar eden mesaj cezası (yalnızca gerçekten aynı cümle; yeni kriter içeren mesaj asla tekrar değildir)
    prev = [fold(m.metin) for m in session.gecmis if m.rol == "user"]
    if not new_k and is_repeat(user_text, prev):
        ds -= 5
        di = min(di, 0)
        logs.append("Tekrar: aynı cümle yinelendi → -5 sabır, ikna artışı yok.")

    # 6) Düşük sabır sönümlemesi (yalnızca Yargıç deltasına uygulanır)
    if session.sabir < DUSUK_SABIR_ESIGI and di > 0:
        half = di // 2
        logs.append(f"Düşük sabır (<{DUSUK_SABIR_ESIGI}): karakter yarım dinliyor, ikna {di:+d}→{half:+d}.")
        di = half

    # 7) Kriter ilerleme bonusu: zorunlu kriter İLK KEZ karşılandığında deterministik ödül
    if new_k and not red:
        bonus = scenario.kriter_bonusu * len(new_k)
        di = max(di, 0) + bonus
        logs.append(f"İlerleme bonusu ✓: {', '.join(scenario.kriter(k).etiket for k in new_k)} "
                    f"ilk kez karşılandı → +{bonus} ikna.")

    ds = max(ds, SABIR_TUR_TABANI)

    # 8) Uygula
    old_i, old_s = session.ikna, session.sabir
    session.sabir = clamp(old_s + ds, 0, 100)
    session.karsilanan_kriterler.extend(new_k)
    for r in red:
        session.kirmizi_sayaci[r] = session.kirmizi_sayaci.get(r, 0) + 1

    # 9) Gizli kilit (ikna tavanı)
    target = clamp(old_i + di, 0, 100)
    cap, reasons = ikna_cap(scenario, session.karsilanan_kriterler)
    if target > cap:
        logs.append(f"Gizli kısıt 🔒: {reasons[0]} (ikna {target}→{cap}).")
        target = max(cap, old_i)

    # 9b) Tamamlanma tabanı: tüm endişeler giderildiyse ikna en az bu banda çıkar (temiz turda)
    all_met = not missing_criteria(scenario, session.karsilanan_kriterler)
    if all_met and not red and target < scenario.tamamlanma_tabani:
        logs.append(f"Tüm endişeler giderildi: ikna {target}→{scenario.tamamlanma_tabani} "
                    "(artık güven veren bir kapanış yeterli).")
        target = scenario.tamamlanma_tabani
    # 9c) Karar turu: son endişenin giderildiği turda karakter henüz karar vermez (kapanış turu gerekir)
    if all_met and new_k and target >= scenario.basari_esigi:
        logs.append(f"Karar turu: son endişe bu turda giderildi; karakter kararını bir sonraki cümleye "
                    f"bırakıyor (ikna {target}→{scenario.basari_esigi - 1}).")
        target = scenario.basari_esigi - 1
    session.ikna = target
    session.tur += 1

    # 10) Bitiş koşulları (öncelik: FAIL > SUCCESS > TIMEOUT)
    if session.sabir <= 0:
        session.durum = Durum.FAIL
        logs.append("Bitiş: sabır tükendi → FAIL.")
    elif session.ikna >= scenario.basari_esigi:
        session.durum = Durum.SUCCESS
        logs.append(f"Bitiş: ikna ≥ {scenario.basari_esigi} → SUCCESS.")
    elif session.tur >= scenario.max_tur:
        session.durum = Durum.TIMEOUT
        logs.append(f"Bitiş: {scenario.max_tur} tur doldu → TIMEOUT.")

    return MotorSonucu(
        ham_ikna_delta=raw_i,
        ham_sabir_delta=raw_s,
        ikna_delta=session.ikna - old_i,
        sabir_delta=session.sabir - old_s,
        ikna=session.ikna,
        sabir=session.sabir,
        ikna_tavani=cap,
        kirmizi_cizgiler=red,
        yeni_kriterler=new_k,
        loglar=logs,
        durum=session.durum,
    )


# ---------------------------------------------------------------------------
# Karne için deterministik metrikler
# ---------------------------------------------------------------------------
def turn_impact(t: Turn) -> float:
    return t.motor.ikna_delta + 0.6 * t.motor.sabir_delta


def compute_score(session: Session, scenario: Senaryo) -> int:
    base = {Durum.SUCCESS: 40, Durum.TIMEOUT: 12, Durum.FAIL: 0, Durum.ACTIVE: 0}[session.durum]
    crit_ratio = len(session.karsilanan_kriterler) / max(1, len(scenario.zorunlu_kriterler))
    red_total = sum(session.kirmizi_sayaci.values())
    score = base + session.ikna * 0.3 + crit_ratio * 20 + session.sabir * 0.1 - red_total * 5
    if session.durum == Durum.SUCCESS:
        score += max(0, scenario.max_tur - session.tur)  # verimlilik bonusu
    return clamp(round(score), 0, 100)


def letter_grade(score: int) -> str:
    for limit, g in ((90, "AA"), (80, "BA"), (70, "BB"), (60, "CB"), (50, "CC"), (40, "DC"), (30, "DD")):
        if score >= limit:
            return g
    return "FF"
