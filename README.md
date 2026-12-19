# 🎭 Prova — Çok Ajanlı & Durum Tabanlı Zor Konuşma Simülatörü

> Karabük Üniversitesi · BSM411 Yapay Zeka dersi projesi

**Prova**, zor bir konuşmayı (sert babadan tatil izni, patrondan zam, ev sahibiyle kira pazarlığı)
gerçeğinden önce yapay zekaya karşı prova etmeni sağlar. Basit bir sohbet botu değildir:
**3 uzman ajan + deterministik durum makinesi + yapılandırılmış JSON çıktı** ile çalışan bir
karar/değerlendirme sistemidir.

---

## 🚀 Hızlı Başlangıç

```bash
pip install -r requirements.txt
cp .env.example .env          # (Windows: copy .env.example .env) — anahtar eklemek isteğe bağlı
python -m backend.main        # veya: uvicorn backend.main:app --reload
```

Tarayıcıda **http://localhost:8000** adresini aç.

- `.env` içinde `OPENAI_API_KEY` **veya** `GEMINI_API_KEY` varsa gerçek LLM kullanılır.
- Anahtar yoksa ya da `MOCK_MODE=true` ise sistem **kural tabanlı Mock modunda** çalışır
  (arayüz, durum makinesi ve karne tamamen test edilebilir; internet gerekmez).
- LLM ağda başarısız olursa her ajan otomatik olarak **yedek (fallback)** moda düşer; demo asla çökmez.
- OpenAI uyumlu servisler (Groq, OpenRouter, Ollama) için `OPENAI_BASE_URL` ve `OPENAI_MODEL` ayarla.
- **Gemini:** `LLM_PROVIDER=gemini`, `GEMINI_MODEL=gemini-3.5-flash-lite` önerilir (eski `gemini-2.0-flash`
  / `gemini-2.5-flash` kapatıldı). Model meşgulse (503) `GEMINI_FALLBACK_MODEL`'e otomatik geçilir.
- **Çevrimdışı:** Chart.js `frontend/chart.umd.min.js` olarak yereldir, fontlar sistemden gelir; arayüz
  internetsiz çalışır. Dosya silinirse tek satırla geri yükle:
  `curl -L -o frontend/chart.umd.min.js https://cdn.jsdelivr.net/npm/chart.js@4.4.7/dist/chart.umd.min.js`

---

## 🧠 Mimari

```
 Kullanıcı mesajı
       │
       ▼
 ┌────────────────────┐   JSON: üslup, taktik, ikna_delta, sabir_delta,
 │ 1. ANALYZER (Yargıç)│   kırmızı çizgiler, karşılanan kriterler, gerekçe, iç ses
 └─────────┬──────────┘   (parse hatasında retry + şema doğrulama + güvenli fallback)
           ▼
 ┌────────────────────┐   • delta clamp (ikna −10..20, sabır −20..5)
 │ 2. STATE ENGINE    │   • hibrit kırmızı çizgi tespiti (LLM + kural güvenlik ağı)
 │   (deterministik)  │   • kırmızı çizgi taban cezası, tekrar eden ihlal cezası
 └─────────┬──────────┘   • gerçek tekrar cezası (detaylandırma cezasız), düşük sabır sönümlemesi
           │              • İLERLEME BONUSU: kriter ilk kez karşılanınca +12 ikna
           │              • TAMAMLANMA TABANI: tüm kriterler bitince ikna ≥ 68
           │              • GİZLİ KİLİTLER (örn. bütçe yoksa ikna ≤ 60)
           │              • KARAR TURU: son endişenin giderildiği turda ikna ≤ 79 (kapanış cümlesi gerekir)
           │              • SÜRELİ KIRMIZI ÇİZGİ: örn. "hocaya şikayet" yalnızca ilk 2 turda ihlal
           │              • bitiş: ikna≥80 SUCCESS · sabır≤0 FAIL · tur≥10 TIMEOUT
           ▼
 ┌────────────────────┐   Güncel skora göre üslup:
 │ 3. PERSONA (Karakter)│ sabır>60 mesafeli · 30–60 şüpheci/sert · <30 sinirli/söz kesen
 └─────────┬──────────┘
           ▼
      Arayüz (barlar, rozetler, iç ses, grafik)

 Oturum bitince ──▶ 4. COACH (Karne): kırılma noktaları, en iyi/kötü hamle,
                    güçlü/zayıf yönler, 3 alternatif cümle.
                    Genel puan ve harf notu deterministik hesaplanır.
```

**Neden bu tasarım?** LLM'ler puanlamada tutarsız olabilir. Bu yüzden LLM yalnızca *öneri* üretir;
son sözü her zaman tekrarlanabilir kurallar söyler. Arayüzdeki **Demo Modu** panelinde
"Yargıç önerisi → Motor kararı" farkı ve tetiklenen her kural canlı olarak görülür.

---

## 📁 Klasör Yapısı

```
backend/
  main.py              FastAPI uç noktaları + statik arayüz servisi
  models.py            Pydantic şemaları (Session, Turn, AnalyzerResult, FinalReport…)
  scenarios.py         6 senaryo: sert_baba (varsayılan), zor_patron, inatci_ev_sahibi,
                       kirgin_partner, sorumsuz_grup_arkadasi, kati_temsilci
  state_engine.py      Deterministik durum makinesi ve puanlama
  services/llm_client.py   OpenAI / Gemini / Mock — SDK'sız, sağlayıcıdan bağımsız
  agents/analyzer.py   Yargıç ajan
  agents/persona.py    Karakter ajan
  agents/coach.py      Koç (karne) ajan
frontend/
  index.html · styles.css · app.js   (derleme gerektirmez, Chart.js CDN)
```

## 🔌 API

| Metot | Yol | Açıklama |
|---|---|---|
| GET  | `/api/health` | Aktif sağlayıcı / model / mock durumu |
| GET  | `/api/scenarios` | Senaryo listesi |
| POST | `/api/session` | `{"scenario_id": "sert_baba"}` → yeni prova |
| POST | `/api/session/{id}/message` | `{"text": "..."}` → tur sonucu (analiz, motor kararı, karakter cevabı, durum) |
| GET  | `/api/session/{id}/report` | Karne (oturum bittikten sonra) |

Etkileşimli API belgesi: **http://localhost:8000/docs**

## 🎬 Sunum İçin Demo Senaryosu (Sert Baba)

1. *Kötü yol:* "Herkes gidiyor ya!" → ekran sarsılır, sabır −20, kırmızı çizgi sayacı yanar.
2. *İyi yol:* bütçe (rakamla) → konaklama/güvenlik → ders takvimi → saygılı kapanış.
   İkna barındaki KİLİT çizgisinin bütçe verilince 60'tan 70'e, sonra 79'a çıkıp kalktığını göster.
   Tüm endişeler giderilince sohbette bir not çıkar; tek bir güven veren kapanış cümlesi
   başarıya götürür (iyi bir konuşma 4–6 turda biter).
3. Bitişte karne otomatik açılır: kırılma noktaları + "Şöyle deseydin" önerileri.

## ☁️ Canlı Deploy (Render)

Repo: `https://github.com/lutfullahsnr/prova-ai`

**Seçenek A — Blueprint (tek tık):** Render Dashboard → **New → Blueprint** → bu repoyu seç.
Kökteki `render.yaml` her şeyi ayarlar (varsayılan sağlayıcı **Gemini**); `GEMINI_API_KEY` değerini sorar.
`OPENAI_API_KEY` (Groq) isteğe bağlıdır; boş bırakılabilir.

**Seçenek B — Elle Web Service:** Render Dashboard → **New → Web Service** → repoyu seç:

| Alan | Değer |
|---|---|
| Runtime | Python 3 |
| Build Command | `pip install -r requirements.txt` |
| Start Command | `uvicorn backend.main:app --host 0.0.0.0 --port $PORT` |
| Health Check Path | `/api/health` |
| Instance Type | Free |

**Environment Variables:**

| Anahtar | Değer |
|---|---|
| `PYTHON_VERSION` | `3.12.8` |
| `MOCK_MODE` | `false` |
| `LLM_PROVIDER` | `gemini` |
| `GEMINI_API_KEY` | *(Gemini anahtarın — gizli)* |
| `GEMINI_MODEL` | `gemini-3.5-flash-lite` |
| `GEMINI_FALLBACK_MODEL` | `gemini-3.1-flash-lite` |
| `LLM_TIMEOUT` | `30` |

Groq'a geçmek için: `LLM_PROVIDER=openai`, `OPENAI_BASE_URL=https://api.groq.com/openai/v1`,
`OPENAI_API_KEY=<Groq anahtarı>`, `OPENAI_MODEL=openai/gpt-oss-120b`, `OPENAI_FALLBACK_MODEL=openai/gpt-oss-20b`.

Notlar:
- `.env` dosyası GitHub'a gitmez (`.gitignore`); Render'da anahtarlar yalnızca dashboard'dan girilir.
- Oturumlar bellekte tutulur: Start Command'a `--workers` eklemeyin; servis yeniden başlarsa açık provalar sıfırlanır.
- Deploy sonrası kontrol: `https://<servis-adı>.onrender.com/api/health` → `"provider": "gemini", "mock": false` görmelisin.
  `"mock": true` görüyorsan `GEMINI_API_KEY` girilmemiş ya da `MOCK_MODE` yanlış demektir.

## ⚠️ Sunum Günü Notu
- **Render ücretsiz planı uyuyabileceği için sunumdan 2–3 dakika önce linki bir kez açıp uyandırın.**
  (15 dk hareketsizlikten sonra servis uyur; ilk açılış ~1 dakika sürebilir.)
- Groq ücretsiz katmanında model başına **dakikada ~8.000 token** sınırı var (bir tur ≈ 3–4 bin token).
  Sınıra gelinirse sistem birkaç saniye bekleyip tekrar dener, sonra yedek modele (`gpt-oss-20b`) geçer,
  en kötü durumda kural tabanlı moda düşer — demo durmaz. Mesajlar arasında doğal bir yazma temposu yeterlidir.
Gemini ücretsiz katmanının günlük/dakikalık kotası vardır (HTTP 429). Kota dolarsa sistem çökmez,
otomatik olarak kural tabanlı moda düşer; ama en iyi demo için sunumdan hemen önce yoğun test yapma.
Garantili offline demo için `.env` içinde `MOCK_MODE=true` yap.
