"""Coach (Karne) Ajanı.

Oturum bitince tüm geçmişi ve tur bazlı puan değişimlerini inceler.
Sayısal kısımlar (genel puan, en iyi/kötü tur, kırılma noktaları) State Engine
verisinden *deterministik* hesaplanır; LLM yalnızca yorum ve yeniden yazım üretir.
"""
from __future__ import annotations

import json
import logging
import re
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from ..models import (AlternatifCumle, DURUM_ETIKET, Durum, FinalReport, Hamle, KirilmaNoktasi,
                      Senaryo, Session, Turn)
from ..services.llm_client import LLMClient
from ..state_engine import compute_score, letter_grade, missing_criteria, turn_impact

log = logging.getLogger("prova.coach")


class _CoachLLM(BaseModel):
    ozet: str
    en_iyi_hamle_neden: str = ""
    en_kotu_hamle_neden: str = ""
    kirilma_aciklamalari: Dict[str, str] = Field(default_factory=dict)
    guclu_yonler: List[str] = Field(default_factory=list)
    zayif_yonler: List[str] = Field(default_factory=list)
    alternatif_cumleler: List[AlternatifCumle] = Field(default_factory=list)


SYSTEM = """Sen "Prova" simülatörünün KOÇ (Coach) ajanısın. Zor bir konuşma provası bitti.
Karneyi KULLANICIYA (provayı yapan kişiye) yazarsın; ona "sen" diye hitap et. Karakter ({karakter}) yalnızca
simülasyondaki karşı taraftır: karneyi ona yazma, onun repliklerini kullanıcıya örnek ya da öneri olarak verme.
Kullanıcıya dürüst, yapıcı, somut ve Türkçe bir karne hazırlarsın. Ton: iyi bir iletişim koçu gibi; samimi ama net.
Sayısal puanlar sana verilmiştir, onları DEĞİŞTİRME; sadece yorumla.
Çıktın SADECE şu şemada tek bir JSON nesnesidir:
{
  "ozet": string,                      // 2-3 cümlelik genel değerlendirme
  "en_iyi_hamle_neden": string,        // verilen en iyi turun neden iyi olduğu (1-2 cümle)
  "en_kotu_hamle_neden": string,       // verilen en kötü turun neden kötü olduğu (1-2 cümle)
  "kirilma_aciklamalari": {"<tur_no>": string},  // verilen her kırılma turu için 1 cümle açıklama
  "guclu_yonler": [string],            // 2-3 madde
  "zayif_yonler": [string],            // 2-3 madde
  "alternatif_cumleler": [             // TAM OLARAK 3 adet; kullanıcının zayıf mesajlarını yeniden yaz
    {"tur": int, "oneri": string, "neden": string}   // "tur": yeniden yazdığın KULLANICI mesajının tur numarası
  ]
}
"Öneri" cümleleri KULLANICININ ağzından ({karakter}'a söylenecek şekilde), doğal, senaryoya özgü ve somut
(rakam/yer/tarih) olsun; kırmızı çizgi sayılan ifadeleri (tehdit, hakaret vb.) öneriye ASLA koyma.
Orijinal cümleyi yazmana gerek yok; sistem onu tur numarasından kendisi ekler."""


def _turn_line(t: Turn, sc: Senaryo) -> str:
    extras = []
    if t.motor.yeni_kriterler:
        extras.append("karşılanan: " + ", ".join(sc.kriter(k).etiket for k in t.motor.yeni_kriterler))
    if t.motor.kirmizi_cizgiler:
        extras.append("KIRMIZI ÇİZGİ: " + ", ".join(sc.kirmizi(r).etiket for r in t.motor.kirmizi_cizgiler))
    ex = f" [{'; '.join(extras)}]" if extras else ""
    return (f"Tur {t.tur} | KULLANICI (karneyi alan): \"{t.kullanici}\" | {sc.karakter_adi} (karakter): \"{t.karakter}\" | "
            f"ikna {t.motor.ikna_delta:+d} → {t.motor.ikna}, sabır {t.motor.sabir_delta:+d} → {t.motor.sabir} | "
            f"taktik: {t.analiz.taktik}, üslup: {t.analiz.uslup}{ex}")


def _breakpoints(session: Session, sc: Senaryo) -> List[KirilmaNoktasi]:
    out: List[KirilmaNoktasi] = []
    for t in session.turlar:
        m = t.motor
        if m.kirmizi_cizgiler:
            out.append(KirilmaNoktasi(tur=t.tur, baslik="Kırmızı çizgi: " + ", ".join(sc.kirmizi(r).etiket for r in m.kirmizi_cizgiler),
                                      aciklama=t.analiz.gerekce, etki=f"{m.sabir_delta:+d} sabır"))
        elif m.sabir_delta <= -10:
            out.append(KirilmaNoktasi(tur=t.tur, baslik="Sabır sert düştü", aciklama=t.analiz.gerekce,
                                      etki=f"{m.sabir_delta:+d} sabır"))
        elif m.yeni_kriterler and m.ikna_delta >= 8:
            out.append(KirilmaNoktasi(tur=t.tur, baslik="Dönüm noktası: " + ", ".join(sc.kriter(k).etiket for k in m.yeni_kriterler),
                                      aciklama=t.analiz.gerekce, etki=f"{m.ikna_delta:+d} ikna"))
        if any("Gizli kısıt" in l for l in m.loglar):
            out.append(KirilmaNoktasi(tur=t.tur, baslik="Gizli kilit devrede 🔒",
                                      aciklama=next(l for l in m.loglar if "Gizli kısıt" in l), etki="ikna tavanı"))
    return out[:6]


def _hamle(t: Optional[Turn]) -> Optional[Hamle]:
    if not t:
        return None
    return Hamle(tur=t.tur, mesaj=t.kullanici, neden=t.analiz.gerekce,
                 etki=f"ikna {t.motor.ikna_delta:+d} · sabır {t.motor.sabir_delta:+d}")


def build_report(llm: LLMClient, scenario: Senaryo, session: Session) -> FinalReport:
    sc = scenario
    turns = session.turlar
    score = compute_score(session, sc)
    best = max(turns, key=turn_impact) if turns else None
    worst = min(turns, key=turn_impact) if turns else None
    if best and worst and best.tur == worst.tur and len(turns) > 1:
        worst = sorted(turns, key=turn_impact)[1]
    breaks = _breakpoints(session, sc)

    report = FinalReport(
        sonuc=session.durum,
        sonuc_etiket=DURUM_ETIKET[session.durum],
        genel_puan=score,
        harf_notu=letter_grade(score),
        ozet="",
        en_iyi_hamle=_hamle(best),
        en_kotu_hamle=_hamle(worst),
        kirilma_noktalari=breaks,
        grafik={"ikna": [sc.baslangic_ikna] + [t.motor.ikna for t in turns],
                "sabir": [sc.baslangic_sabir] + [t.motor.sabir for t in turns]},
        istatistik={
            "tur": session.tur, "max_tur": sc.max_tur,
            "karsilanan": len(session.karsilanan_kriterler), "toplam_kriter": len(sc.zorunlu_kriterler),
            "karsilanan_kriterler": [sc.kriter(k).etiket for k in session.karsilanan_kriterler],
            "eksik_kriterler": [sc.kriter(k).etiket for k in missing_criteria(sc, session.karsilanan_kriterler)],
            "kirmizi_cizgi_sayisi": sum(session.kirmizi_sayaci.values()),
            "son_ikna": session.ikna, "son_sabir": session.sabir,
        },
    )

    if not llm.is_mock and turns:
        try:
            prompt = (
                f"SENARYO: {sc.baslik} — {sc.hedef}\nKarakter: {sc.karakter_adi} ({sc.karakter_rolu})\n"
                f"Zorunlu kriterler: {', '.join(k.etiket for k in sc.zorunlu_kriterler)}\n"
                f"Kırmızı çizgiler: {', '.join(r.etiket for r in sc.kirmizi_cizgiler)}\n\n"
                f"SONUÇ: {report.sonuc_etiket} | Genel puan: {score}/100 ({report.harf_notu})\n"
                f"Karşılanan: {report.istatistik['karsilanan_kriterler']} | Eksik: {report.istatistik['eksik_kriterler']}\n\n"
                "TUR TUR KONUŞMA:\n" + "\n".join(_turn_line(t, sc) for t in turns) + "\n\n"
                f"En iyi tur: {best.tur if best else '-'} | En kötü tur: {worst.tur if worst else '-'}\n"
                f"Kırılma turları: {[b.tur for b in breaks]}\n\nŞemaya uygun JSON'u döndür."
            )
            data = llm.chat_json(SYSTEM.replace("{karakter}", sc.karakter_adi), prompt, validate=_CoachLLM.model_validate, retries=1,
                                 temperature=0.5, max_tokens=1400)
            report.ozet = data.ozet
            if report.en_iyi_hamle and data.en_iyi_hamle_neden:
                report.en_iyi_hamle.neden = data.en_iyi_hamle_neden
            if report.en_kotu_hamle and data.en_kotu_hamle_neden:
                report.en_kotu_hamle.neden = data.en_kotu_hamle_neden
            for b in report.kirilma_noktalari:
                if str(b.tur) in data.kirilma_aciklamalari:
                    b.aciklama = data.kirilma_aciklamalari[str(b.tur)]
            report.guclu_yonler = data.guclu_yonler[:4]
            report.zayif_yonler = data.zayif_yonler[:4]
            report.alternatif_cumleler = _ground_alternatives(data.alternatif_cumleler, sc, session)[:3] \
                or _mock_alternatives(sc, session)
            report.kaynak = "llm"
            return report
        except Exception as e:
            log.error("Coach LLM başarısız, kural tabanlı karneye düşülüyor: %s", e)
            _fill_mock(report, sc, session)
            report.kaynak = "fallback"
            return report

    _fill_mock(report, sc, session)
    report.kaynak = "mock"
    return report


def _ground_alternatives(alts: List[AlternatifCumle], sc: Senaryo, session: Session) -> List[AlternatifCumle]:
    """"Senin cümlen" alanını LLM'e bırakmaz: o turdaki GERÇEK kullanıcı mesajıyla doldurur.
    Geçersiz tur numarası → genel öneri (tur=0, orijinal boş). Karakter etiketli/ağızlı öneriler atılır."""
    by_turn = {t.tur: t.kullanici for t in session.turlar}
    out: List[AlternatifCumle] = []
    for a in alts:
        oneri = re.sub(rf"^\s*({re.escape(sc.karakter_adi)}|Kullanıcı|Sen)\s*:\s*", "", a.oneri or "",
                       flags=re.IGNORECASE).strip().strip('"“”«»').strip()
        if not oneri or sc.karakter_adi.lower() + ":" in (a.oneri or "").lower()[:40]:
            continue
        tur = a.tur if a.tur in by_turn else 0
        out.append(AlternatifCumle(tur=tur, orijinal=by_turn.get(tur, ""), oneri=oneri, neden=a.neden))
    return out


# ---------------------------------------------------------------------------
# Kural tabanlı karne
# ---------------------------------------------------------------------------
def _mock_alternatives(sc: Senaryo, session: Session) -> List[AlternatifCumle]:
    """Yalnızca zayıf/kırmızı çizgili turları yeniden yazar; iyi hamlelere dokunmaz.
    Yer kalırsa hiç değinilmemiş endişeler için örnek cümle önerir."""
    ex = sc.mock.ornek_cumle
    out: List[AlternatifCumle] = []
    used = set()
    eksik = [k for k in missing_criteria(sc, session.karsilanan_kriterler) if k in ex]
    weak = [t for t in sorted(session.turlar, key=turn_impact)
            if t.motor.kirmizi_cizgiler or turn_impact(t) < 4]
    for t in weak:
        if len(out) == 3:
            break
        key = next((r for r in t.motor.kirmizi_cizgiler if r in ex and r not in used), None)
        why = "Kırmızı çizgiye basmadan, saygıyı koruyarak aynı niyeti ifade eder."
        if not key:
            key = next((k for k in eksik if k not in used), None)
            why = (f"Genel bir cümle yerine karakterin gizli endişesini "
                   f"({sc.kriter(key).etiket if key else ''}) somut bir detayla giderir.")
        if not key:
            continue
        used.add(key)
        out.append(AlternatifCumle(tur=t.tur, orijinal=t.kullanici, oneri=ex[key], neden=why))
    for k in eksik:
        if len(out) == 3:
            break
        if k not in used:
            used.add(k)
            out.append(AlternatifCumle(tur=0, oneri=ex[k],
                                       neden=f"Hiç değinmediğin endişe: {sc.kriter(k).etiket}. Bu cümle kilidi açardı."))
    return out


def _fill_mock(r: FinalReport, sc: Senaryo, session: Session) -> None:
    st = r.istatistik
    red = st["kirmizi_cizgi_sayisi"]
    sonuc_cumle = {
        Durum.SUCCESS: f"{sc.karakter_adi} sonunda ikna oldu",
        Durum.FAIL: f"{sc.karakter_adi}'in sabrı tükendi ve konuşma kapandı",
        Durum.TIMEOUT: "Süre doldu ve net bir 'evet' alınamadı",
        Durum.ACTIVE: "Konuşma yarıda kaldı",
    }[r.sonuc]
    r.ozet = (f"{sonuc_cumle}. {st['tur']} turda {st['toplam_kriter']} kritik endişeden {st['karsilanan']} "
              f"tanesini giderdin" + (f" ve {red} kez kırmızı çizgiye bastın." if red else ", hiç kırmızı çizgiye basmadın.")
              + (f" Eksik kalan: {', '.join(st['eksik_kriterler'])}." if st["eksik_kriterler"] else ""))
    taktikler = [t.analiz.taktik for t in session.turlar]
    guclu, zayif = [], []
    if st["karsilanan_kriterler"]:
        guclu.append("Şu endişeleri somut biçimde giderdin: " + ", ".join(st["karsilanan_kriterler"]) + ".")
    if not red:
        guclu.append("Baştan sona saygılı bir üslup korudun.")
    if "taviz/pazarlık" in taktikler:
        guclu.append("Taviz önererek karşı tarafa kontrol hissi verdin.")
    if "veri/plan sunma" in taktikler:
        guclu.append("Rakam ve planla konuşman güvenilirliğini artırdı.")
    if red:
        zayif.append(f"{red} kez kırmızı çizgiye bastın; her ihlal sabrı ciddi biçimde düşürdü.")
    if st["eksik_kriterler"]:
        zayif.append("Hiç değinmediğin endişe(ler): " + ", ".join(st["eksik_kriterler"]) + " — gizli kilit ikna tavanını sınırladı.")
    if taktikler.count("belirsiz talep") >= 2:
        zayif.append("Birden fazla turda somut içerik olmadan genel taleplerde bulundun.")
    if st["son_sabir"] < 30:
        zayif.append("Karşı tarafın sabrını tükenme noktasına getirdin; sinirliyken iyi argümanlar bile yarım duyulur.")
    r.guclu_yonler = guclu or ["Provaya başlamak bile cesaret ister — şimdi tekrar dene!"]
    r.zayif_yonler = zayif or ["Daha az turda sonuca ulaşmak için ilk mesajda planını özetleyebilirsin."]
    r.alternatif_cumleler = _mock_alternatives(sc, session)
