"""Prova — Pydantic şemaları.

Tüm ajanlar arası veri alışverişi bu tipli şemalar üzerinden yapılır.
LLM çıktıları bile önce bu şemalardan geçirilir (Structured Output).
"""
from __future__ import annotations

import time
import uuid
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, field_validator


# ---------------------------------------------------------------------------
# Yardımcılar
# ---------------------------------------------------------------------------
def _to_int(v: Any, default: int = 0) -> int:
    try:
        return int(round(float(v)))
    except (TypeError, ValueError):
        return default


def _to_str_list(v: Any) -> List[str]:
    if v is None:
        return []
    if isinstance(v, str):
        return [v.strip()] if v.strip() else []
    if isinstance(v, (list, tuple, set)):
        return [str(x).strip() for x in v if str(x).strip()]
    return []


class Durum(str, Enum):
    ACTIVE = "ACTIVE"
    SUCCESS = "SUCCESS"
    FAIL = "FAIL"
    TIMEOUT = "TIMEOUT"


DURUM_ETIKET = {
    Durum.ACTIVE: "Devam Ediyor",
    Durum.SUCCESS: "İkna Oldu",
    Durum.FAIL: "Konuşma Bitti",
    Durum.TIMEOUT: "Süre Doldu",
}


# ---------------------------------------------------------------------------
# Senaryo tanımları
# ---------------------------------------------------------------------------
class Kriter(BaseModel):
    id: str
    etiket: str
    aciklama: str
    anahtarlar: List[str] = Field(default_factory=list)  # mock analiz için (geniş)
    # LLM modunda güvenlik ağı: Yargıç kaçırırsa yalnızca bu DAR/KESİN ifadeler kriteri kanıtlar.
    # "re:" ile başlayan girdi düzenli ifadedir (katlanmış ASCII metne uygulanır).
    kesin_anahtarlar: List[str] = Field(default_factory=list)


class KirmiziCizgi(BaseModel):
    id: str
    etiket: str
    aciklama: str
    anahtarlar: List[str] = Field(default_factory=list)
    sabir_cezasi: int = 15
    gecerli_tur_sayisi: Optional[int] = None  # örn. 2 → yalnızca ilk 2 turda ihlal sayılır, sonra meşru sınır
    taktik: str = ""  # mock analizde bu ihlalin taktik etiketi (boşsa varsayılan eşleme)

    def aktif(self, tamamlanan_tur: int) -> bool:
        return self.gecerli_tur_sayisi is None or tamamlanan_tur < self.gecerli_tur_sayisi


class Kilit(BaseModel):
    """Gizli kısıt: kriter karşılanmadan ikna bu tavanı geçemez."""
    kriter_id: str
    ikna_tavani: int
    aciklama: str


class MockSatirlar(BaseModel):
    kirmizi_tepki: Dict[str, List[str]] = Field(default_factory=dict)
    kriter_onay: Dict[str, List[str]] = Field(default_factory=dict)
    kriter_soru: Dict[str, List[str]] = Field(default_factory=dict)
    ruh_hali: Dict[str, List[str]] = Field(default_factory=dict)  # dinliyor / supheci / sinirli
    final: Dict[str, List[str]] = Field(default_factory=dict)  # SUCCESS / FAIL / TIMEOUT
    kapanis_bekliyor: List[str] = Field(default_factory=list)  # tüm endişeler giderildi, son güvence bekleniyor
    ic_ses_kirmizi: List[str] = Field(default_factory=list)
    ic_ses_olumlu: List[str] = Field(default_factory=list)
    ic_ses_notr: List[str] = Field(default_factory=list)
    ornek_cumle: Dict[str, str] = Field(default_factory=dict)  # kriter/kırmızı çizgi id -> iyi cümle


class Senaryo(BaseModel):
    id: str
    baslik: str
    alt_baslik: str
    emoji: str
    karakter_adi: str
    karakter_rolu: str
    hedef: str
    baglam: str
    karakter_profili: str
    rol_notu: str = ""  # Persona için: kullanıcı kim, kim ne yaptı (rol karışmasını önler)
    acilis: str
    baslangic_ikna: int
    baslangic_sabir: int
    max_tur: int = 10
    basari_esigi: int = 80
    kriter_bonusu: int = 12          # kriter ilk kez karşılanınca motorun verdiği ek ikna
    tamamlanma_tabani: int = 68      # tüm kriterler karşılanınca ikna en az bu değere çıkar
    zorunlu_kriterler: List[Kriter]
    kirmizi_cizgiler: List[KirmiziCizgi]
    kilitler: List[Kilit] = Field(default_factory=list)
    agresyon_cizgisi: Optional[str] = None  # BÜYÜK HARF / !!! hangi kırmızı çizgiye sayılır
    ipuclari: List[str] = Field(default_factory=list)
    mock: MockSatirlar = Field(default_factory=MockSatirlar)

    def kriter(self, kid: str) -> Optional[Kriter]:
        return next((k for k in self.zorunlu_kriterler if k.id == kid), None)

    def kirmizi(self, rid: str) -> Optional[KirmiziCizgi]:
        return next((r for r in self.kirmizi_cizgiler if r.id == rid), None)

    def public(self) -> Dict[str, Any]:
        """Arayüze gönderilen (gizli kısıtları ve mock metinleri içermeyen) görünüm."""
        return {
            "id": self.id,
            "baslik": self.baslik,
            "alt_baslik": self.alt_baslik,
            "emoji": self.emoji,
            "karakter_adi": self.karakter_adi,
            "karakter_rolu": self.karakter_rolu,
            "hedef": self.hedef,
            "baglam": self.baglam,
            "baslangic_ikna": self.baslangic_ikna,
            "baslangic_sabir": self.baslangic_sabir,
            "max_tur": self.max_tur,
            "basari_esigi": self.basari_esigi,
            "ipuclari": self.ipuclari,
            "zorunlu_kriterler": [{"id": k.id, "etiket": k.etiket, "aciklama": k.aciklama} for k in self.zorunlu_kriterler],
            "kirmizi_cizgiler": [{"id": r.id, "etiket": r.etiket,
                                  "aciklama": r.aciklama + (f" (yalnızca ilk {r.gecerli_tur_sayisi} turda)" if r.gecerli_tur_sayisi else "")}
                                 for r in self.kirmizi_cizgiler],
        }


# ---------------------------------------------------------------------------
# Ajan çıktıları
# ---------------------------------------------------------------------------
class AnalyzerResult(BaseModel):
    """Yargıç ajanın zorunlu JSON şeması."""
    uslup: str = "nötr"
    taktik: str = "belirsiz"
    ikna_delta: int = 0
    sabir_delta: int = 0
    tetiklenen_kirmizi_cizgiler: List[str] = Field(default_factory=list)
    karsilanan_kriterler: List[str] = Field(default_factory=list)
    gerekce: str = ""
    ic_ses: str = ""
    kaynak: str = "llm"  # llm | mock | fallback

    @field_validator("ikna_delta", "sabir_delta", mode="before")
    @classmethod
    def _int(cls, v: Any) -> int:
        return _to_int(v)

    @field_validator("tetiklenen_kirmizi_cizgiler", "karsilanan_kriterler", mode="before")
    @classmethod
    def _list(cls, v: Any) -> List[str]:
        return _to_str_list(v)

    @field_validator("uslup", "taktik", "gerekce", "ic_ses", mode="before")
    @classmethod
    def _str(cls, v: Any) -> str:
        return "" if v is None else str(v).strip()


class PersonaResponse(BaseModel):
    metin: str
    ruh_hali: str
    ruh_hali_etiket: str
    kaynak: str = "llm"


class MotorSonucu(BaseModel):
    """Durum makinesinin (State Engine) bir turdaki deterministik kararı."""
    ham_ikna_delta: int
    ham_sabir_delta: int
    ikna_delta: int
    sabir_delta: int
    ikna: int
    sabir: int
    ikna_tavani: int
    kirmizi_cizgiler: List[str] = Field(default_factory=list)
    yeni_kriterler: List[str] = Field(default_factory=list)
    loglar: List[str] = Field(default_factory=list)
    durum: Durum = Durum.ACTIVE


class Turn(BaseModel):
    tur: int
    kullanici: str
    karakter: str = ""
    analiz: AnalyzerResult
    motor: MotorSonucu
    ruh_hali: str = ""
    sureler_ms: Dict[str, int] = Field(default_factory=dict)


class ChatMessage(BaseModel):
    rol: str  # user | persona
    metin: str


# ---------------------------------------------------------------------------
# Karne
# ---------------------------------------------------------------------------
class Hamle(BaseModel):
    tur: int = 0
    mesaj: str = ""
    neden: str = ""
    etki: str = ""


class KirilmaNoktasi(BaseModel):
    tur: int
    baslik: str
    aciklama: str
    etki: str = ""


class AlternatifCumle(BaseModel):
    tur: int = 0
    orijinal: str = ""
    oneri: str
    neden: str = ""


class FinalReport(BaseModel):
    sonuc: Durum
    sonuc_etiket: str
    genel_puan: int
    harf_notu: str
    ozet: str
    en_iyi_hamle: Optional[Hamle] = None
    en_kotu_hamle: Optional[Hamle] = None
    kirilma_noktalari: List[KirilmaNoktasi] = Field(default_factory=list)
    guclu_yonler: List[str] = Field(default_factory=list)
    zayif_yonler: List[str] = Field(default_factory=list)
    alternatif_cumleler: List[AlternatifCumle] = Field(default_factory=list)
    grafik: Dict[str, List[int]] = Field(default_factory=dict)
    istatistik: Dict[str, Any] = Field(default_factory=dict)
    kaynak: str = "llm"


# ---------------------------------------------------------------------------
# Oturum
# ---------------------------------------------------------------------------
class Session(BaseModel):
    id: str = Field(default_factory=lambda: uuid.uuid4().hex[:12])
    senaryo_id: str
    ikna: int
    sabir: int
    tur: int = 0
    durum: Durum = Durum.ACTIVE
    karsilanan_kriterler: List[str] = Field(default_factory=list)
    kirmizi_sayaci: Dict[str, int] = Field(default_factory=dict)
    gecmis: List[ChatMessage] = Field(default_factory=list)
    turlar: List[Turn] = Field(default_factory=list)
    rapor: Optional[FinalReport] = None
    olusturma: float = Field(default_factory=time.time)


# ---------------------------------------------------------------------------
# API istekleri
# ---------------------------------------------------------------------------
class CreateSessionRequest(BaseModel):
    scenario_id: str = "sert_baba"


class MessageRequest(BaseModel):
    text: str = Field(min_length=1, max_length=800)
