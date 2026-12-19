"""Persona (Karakter) Ajanı.

State Engine'in güncellediği ikna/sabır skorlarını girdi olarak alır ve
o anki ruh haline uygun üslupla, karaktere bürünerek kısa bir cevap üretir.
"""
from __future__ import annotations

import logging
import random
import re
from typing import List

from ..models import AnalyzerResult, Durum, MotorSonucu, PersonaResponse, Senaryo, Session
from ..services.llm_client import LLMClient, format_transcript
from ..state_engine import missing_criteria, mood

log = logging.getLogger("prova.persona")

RUH_HALI_TALIMAT = {
    "dinliyor": "Sabrın yüksek: mesafeli ama dinliyorsun. Ölçülü konuş, gerekirse bir soru sor.",
    "supheci": "Sabrın azalıyor: şüpheci ve sertsin. Kısa, iğneleyici cümleler kur, kanıt iste.",
    "sinirli": "Sabrın tükenmek üzere: kısa, sinirli, söz kesen cevaplar ver. En fazla 1-2 kısa cümle.",
}

DURUM_TALIMAT = {
    Durum.SUCCESS: "KONUŞMA BİTTİ — İKNA OLDUN. Karakterine uygun şekilde (gerekirse şartlar koyarak) 'evet' de.",
    Durum.FAIL: "KONUŞMA BİTTİ — SABRIN TÜKENDİ. Konuşmayı sert biçimde sonlandır, talebi kesin olarak reddet.",
    Durum.TIMEOUT: "KONUŞMA BİTTİ — ZAMAN DOLDU. Konuşmayı erteleyerek kapat; şimdilik cevap hayır/belirsiz.",
}


MAX_CUMLE = 3


def _system(scenario: Senaryo) -> str:
    return f"""Sen bir rol yapma simülasyonunda "{scenario.karakter_adi}" karakterisin ({scenario.karakter_rolu}).
KARAKTER PROFİLİ: {scenario.karakter_profili}
SAHNE: {scenario.baglam}

ROLLER — KARIŞTIRMA:
- SEN {scenario.karakter_adi}'sın. Karşındaki kişi ("Kullanıcı") seninle konuşuyor ve şunu başarmaya çalışıyor:
  «{scenario.hedef}» (bu cümledeki "sen" KULLANICIDIR, sen değilsin).
- {scenario.rol_notu}
- Kullanıcının özürlerini, sözlerini, tehditlerini ve önerilerini kendi ağzına alma; onlara yalnızca {scenario.karakter_adi} olarak TEPKİ ver.

KURALLAR:
- Her zaman karakterde kal, doğal ve günlük Türkçe konuş. Asla yapay zeka olduğunu söyleme.
- Cevabın EN FAZLA {MAX_CUMLE} kısa cümle olsun. Vurucu ol, nutuk atma.
- Daha önce sorduğun bir soruyu TEKRAR SORMA. Kullanıcı bir konuyu cevapladıysa onu kabul et ve başka bir konuya geç.
- Sahnede, profilde ya da kullanıcının mesajlarında geçmeyen saat, tarih, rakam, isim veya olay UYDURMA.
- Puanlardan, skorlardan, "kriter" kelimesinden asla bahsetme.
- Sana "KONUŞMA BİTTİ" denmedikçe ASLA kesin onay ("izin verdim", "tamam git", "onaylıyorum") ya da kesin ret verme;
  ne kadar yumuşamış olursan ol, kararı askıda tut ve son bir güvence iste.
- Sadece karakterin söylediği sözü yaz; tırnak, isim etiketi veya sahne açıklaması ekleme."""


def _user_prompt(scenario: Senaryo, session: Session, text: str, analysis: AnalyzerResult, motor: MotorSonucu) -> str:
    mkey, mlabel = mood(motor.sabir)
    eksik = [scenario.kriter(k) for k in missing_criteria(scenario, session.karsilanan_kriterler)]
    parts: List[str] = [
        f"İÇ DURUMUN: ikna {motor.ikna}/100, sabır {motor.sabir}/100 → ruh hali: {mlabel}.",
        RUH_HALI_TALIMAT[mkey],
    ]
    if motor.kirmizi_cizgiler:
        parts.append("Kullanıcı az önce seni kızdıran bir şey yaptı: "
                     + ", ".join(scenario.kirmizi(r).aciklama for r in motor.kirmizi_cizgiler)
                     + " Buna karakterine uygun sert bir tepki ver.")
    if motor.yeni_kriterler:
        parts.append("Kullanıcı şu endişeni gidermeye çalıştı, bunu (isteksizce de olsa) kabul et: "
                     + ", ".join(scenario.kriter(k).aciklama for k in motor.yeni_kriterler))
    if not eksik and session.durum == Durum.ACTIVE:
        parts.append("Tüm temel endişelerin giderildi; neredeyse ikna oldun. Bunu belli et (yumuşa) ama hemen "
                     "'evet' deme: kullanıcıdan son bir güvence, söz veya net bir teklif iste.")
    if eksik and session.durum == Durum.ACTIVE:
        parts.append(f"Hâlâ içinden geçen ama dile getirilmemiş endişe: {eksik[0].aciklama} "
                     "Uygunsa bununla ilgili dolaylı bir soru sor.")
    sorular = _previous_questions(session)
    if sorular:
        parts.append("Daha önce sorduğun sorular (bunları TEKRAR SORMA): " + " | ".join(sorular))
    parts.append(f"Az önceki iç sesin: \"{analysis.ic_ses}\"")
    if session.durum != Durum.ACTIVE:
        parts.append(DURUM_TALIMAT[session.durum])
    return f"""KONUŞMA GEÇMİŞİ:
{format_transcript(session.gecmis, scenario.karakter_adi)}
Kullanıcı: {text}

{chr(10).join(parts)}

Şimdi {scenario.karakter_adi} olarak cevap ver:"""


def _previous_questions(session: Session, limit: int = 4) -> List[str]:
    """Karakterin önceki cevaplarındaki soru cümleleri (tekrarı engellemek için prompta verilir)."""
    out: List[str] = []
    for m in session.gecmis:
        if m.rol != "persona":
            continue
        for q in re.findall(r"[^.!?]*\?", m.metin):
            q = q.strip()
            if len(q) > 8:
                out.append(q)
    return out[-limit:]


def _limit_sentences(t: str, n: int = MAX_CUMLE) -> str:
    parts = [p for p in re.split(r"(?<=[.!?…])\s+", t.strip()) if p]
    return " ".join(parts[:n]) if len(parts) > n else t


def _clean(t: str, name: str) -> str:
    t = t.strip().strip('"“”').strip()
    t = re.sub(rf"^({re.escape(name)}|Karakter)\s*:\s*", "", t, flags=re.IGNORECASE)
    t = re.sub(r"\s+", " ", t)
    t = _limit_sentences(t)
    if len(t) > 420:
        cut = t[:420]
        t = cut[: max(cut.rfind("."), cut.rfind("?"), cut.rfind("!")) + 1] or cut
    return t


def respond(llm: LLMClient, scenario: Senaryo, session: Session, text: str,
            analysis: AnalyzerResult, motor: MotorSonucu) -> PersonaResponse:
    mkey, mlabel = mood(motor.sabir)
    if not llm.is_mock:
        try:
            raw = llm.chat(_system(scenario), _user_prompt(scenario, session, text, analysis, motor),
                           temperature=0.8, max_tokens=220)
            cleaned = _clean(raw, scenario.karakter_adi)
            if cleaned:
                return PersonaResponse(metin=cleaned, ruh_hali=mkey, ruh_hali_etiket=mlabel, kaynak="llm")
        except Exception as e:
            log.error("Persona LLM başarısız, şablon cevaba düşülüyor: %s", e)
        resp = mock_respond(scenario, session, motor)
        resp.kaynak = "fallback"
        return resp
    return mock_respond(scenario, session, motor)


# ---------------------------------------------------------------------------
# Kural tabanlı karakter
# ---------------------------------------------------------------------------
def mock_respond(scenario: Senaryo, session: Session, motor: MotorSonucu) -> PersonaResponse:
    rnd = random.Random(f"{session.id}-{session.tur}")
    m = scenario.mock
    mkey, mlabel = mood(motor.sabir)

    def pick(lst: List[str]) -> str:
        return rnd.choice(lst) if lst else ""

    eksik = missing_criteria(scenario, session.karsilanan_kriterler)
    if session.durum != Durum.ACTIVE:
        text = pick(m.final.get(session.durum.value, []))
    elif motor.kirmizi_cizgiler:
        text = pick(m.kirmizi_tepki.get(motor.kirmizi_cizgiler[0], [])) or pick(m.ruh_hali.get("sinirli", []))
    elif motor.yeni_kriterler:
        text = pick(m.kriter_onay.get(motor.yeni_kriterler[0], []))
        if eksik and mkey != "sinirli":
            text += " " + pick(m.kriter_soru.get(eksik[0], []))
        elif not eksik and m.kapanis_bekliyor:
            text += " " + pick(m.kapanis_bekliyor)
    elif not eksik and m.kapanis_bekliyor:
        text = pick(m.kapanis_bekliyor)
    else:
        text = pick(m.ruh_hali.get(mkey, []))
        if eksik:
            text += " " + pick(m.kriter_soru.get(rnd.choice(eksik[:2]), []))
    return PersonaResponse(metin=text.strip() or "Hı.", ruh_hali=mkey, ruh_hali_etiket=mlabel, kaynak="mock")
