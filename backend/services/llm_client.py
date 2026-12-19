"""Sağlayıcıdan bağımsız LLM istemcisi.

- OpenAI (veya OpenAI uyumlu: Groq, OpenRouter, Ollama... `OPENAI_BASE_URL` ile)
- Google Gemini
- MOCK: anahtar yoksa ya da MOCK_MODE=true ise ajanlar kural tabanlı moda geçer.

Harici SDK gerektirmez; yalnızca Python standart kütüphanesi (urllib) kullanılır.
"""
from __future__ import annotations

import json
import logging
import os
import re
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, TypeVar

from dotenv import load_dotenv

log = logging.getLogger("prova.llm")
T = TypeVar("T")

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")


class LLMError(RuntimeError):
    pass


def _truthy(v: Optional[str]) -> bool:
    return (v or "").strip().lower() in {"1", "true", "yes", "on", "evet"}


_FENCE = re.compile(r"```(?:json|JSON)?\s*(.*?)```", re.DOTALL)


def _first_balanced(t: str) -> Optional[str]:
    """Metindeki ilk dengeli {...} bloğunu (string içindeki parantezleri sayma) döndürür."""
    start = t.find("{")
    while start != -1:
        depth, in_str, esc = 0, False, False
        for i in range(start, len(t)):
            ch = t[i]
            if in_str:
                if esc:
                    esc = False
                elif ch == "\\":
                    esc = True
                elif ch == '"':
                    in_str = False
            elif ch == '"':
                in_str = True
            elif ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    return t[start:i + 1]
        start = t.find("{", start + 1)
    return None


def _loads_lenient(t: str) -> Any:
    try:
        return json.loads(t)
    except json.JSONDecodeError:
        # Sık LLM hatası: sondaki virgül  {"a": 1,}
        return json.loads(re.sub(r",\s*([}\]])", r"\1", t))


def extract_json(text: str) -> Dict[str, Any]:
    """LLM çıktısından JSON nesnesini sağlam biçimde ayıklar.

    Desteklenenler: ```json ... ``` çitleri (metnin herhangi bir yerinde), JSON öncesi/sonrası
    açıklama metni, tek elemanlı dizi ([{...}]) olarak dönen yanıtlar, sondaki virgüller.
    """
    if not text or not text.strip():
        raise ValueError("boş yanıt")
    t = text.strip().lstrip("\ufeff")
    candidates = [m.strip() for m in _FENCE.findall(t)] + [t]
    for cand in candidates:
        for chunk in (cand, _first_balanced(cand)):
            if not chunk:
                continue
            try:
                obj = _loads_lenient(chunk)
            except (json.JSONDecodeError, ValueError):
                continue
            if isinstance(obj, list) and obj and isinstance(obj[0], dict):
                obj = obj[0]
            if isinstance(obj, dict):
                return obj
    raise ValueError("geçerli bir JSON nesnesi bulunamadı")


class LLMClient:
    def __init__(self) -> None:
        self.timeout = float(os.getenv("LLM_TIMEOUT", "30"))
        self.openai_key = os.getenv("OPENAI_API_KEY", "").strip()
        self.gemini_key = os.getenv("GEMINI_API_KEY", "").strip()
        self.openai_model = os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip()
        self.gemini_model = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip()
        # Birincil model meşgul (503) / kapalı (404) / zaman aşımı olursa denenecek yedek
        self.gemini_fallback = os.getenv("GEMINI_FALLBACK_MODEL", "gemini-3.5-flash-lite").strip()
        # auto | off | minimal | low | medium | high  (Gemini 3.x "thinkingLevel")
        self.gemini_thinking = os.getenv("GEMINI_THINKING", "auto").strip().lower()
        self._no_thinking: set = set()  # thinking ayarını reddeden modeller
        self.openai_base = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
        # OpenAI uyumlu sağlayıcıda (örn. Groq) birincil model kapalı/kotası dolu ise denenecek yedek
        self.openai_fallback = os.getenv("OPENAI_FALLBACK_MODEL", "").strip()
        # Düşünen modeller (gpt-oss, o-serisi) için: low | medium | high | off
        self.openai_reasoning = os.getenv("OPENAI_REASONING_EFFORT", "low").strip().lower()
        pref = os.getenv("LLM_PROVIDER", "auto").strip().lower()

        if _truthy(os.getenv("MOCK_MODE")):
            self.provider = "mock"
        elif pref == "openai" and self.openai_key:
            self.provider = "openai"
        elif pref == "gemini" and self.gemini_key:
            self.provider = "gemini"
        elif self.openai_key:
            self.provider = "openai"
        elif self.gemini_key:
            self.provider = "gemini"
        else:
            self.provider = "mock"

    # ------------------------------------------------------------------
    @property
    def is_mock(self) -> bool:
        return self.provider == "mock"

    @property
    def model(self) -> str:
        return {"openai": self.openai_model, "gemini": self.gemini_model}.get(self.provider, "kural-tabanli")

    def info(self) -> Dict[str, str]:
        return {"provider": self.provider, "model": self.model}

    # ------------------------------------------------------------------
    def chat(self, system: str, user: str, *, json_mode: bool = False,
             temperature: float = 0.7, max_tokens: int = 700) -> str:
        if self.is_mock:
            raise LLMError("Mock modunda LLM çağrısı yapılamaz")
        if self.provider == "openai":
            return self._openai(system, user, json_mode, temperature, max_tokens)
        return self._gemini(system, user, json_mode, temperature, max_tokens)

    def chat_json(self, system: str, user: str, validate: Callable[[Dict[str, Any]], T], *,
                  retries: int = 2, temperature: float = 0.3, max_tokens: int = 900) -> T:
        """JSON çıktı ister; parse/şema hatasında hatayı LLM'e geri bildirerek yeniden dener."""
        last_err: Optional[Exception] = None
        prompt = user
        for attempt in range(retries + 1):
            try:
                raw = self.chat(system, prompt, json_mode=True, temperature=temperature, max_tokens=max_tokens)
                return validate(extract_json(raw))
            except LLMError as e:  # ağ / API hatası — tekrar denemeye değer
                last_err = e
                log.warning("LLM çağrısı başarısız (deneme %d): %s", attempt + 1, e)
                if attempt >= 1 or "HTTP 4" in str(e):  # ağ/anahtar hatasında demoyu dondurma
                    break
            except Exception as e:  # parse / doğrulama hatası
                last_err = e
                log.warning("JSON doğrulanamadı (deneme %d): %s", attempt + 1, e)
                prompt = (user + "\n\nÖNEMLİ: Önceki yanıtın geçerli JSON değildi ya da şemaya uymadı "
                          f"({str(e)[:160]}). SADECE istenen şemada tek bir JSON nesnesi döndür.")
        raise LLMError(f"JSON çıktı alınamadı: {last_err}")

    # ------------------------------------------------------------------
    def _post(self, url: str, payload: Dict[str, Any], headers: Dict[str, str]) -> Dict[str, Any]:
        data = json.dumps(payload).encode("utf-8")
        # Groq gibi Cloudflare arkasındaki API'ler urllib'in varsayılan User-Agent'ını 403/1010 ile engeller.
        req = urllib.request.Request(url, data=data, method="POST",
                                     headers={"Content-Type": "application/json", "Accept": "application/json",
                                              "User-Agent": "prova-sim/1.0 (+python-urllib)", **headers})
        for attempt in range(2):
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                    return json.loads(resp.read().decode("utf-8"))
            except urllib.error.HTTPError as e:
                body = e.read().decode("utf-8", "ignore")[:300]
                # Dakikalık hız limiti (429): sağlayıcı kısa bir bekleme öneriyorsa bekle ve bir kez daha dene
                if e.code == 429 and attempt == 0:
                    wait = self._retry_after(e, body)
                    if wait is not None and wait <= 8:
                        log.info("Hız limiti: %.1f sn beklenip tekrar deneniyor.", wait)
                        time.sleep(wait + 0.3)
                        continue
                raise LLMError(f"HTTP {e.code}: {body}") from e
            except (urllib.error.URLError, TimeoutError, OSError) as e:
                raise LLMError(f"Bağlantı hatası: {e}") from e
        raise LLMError("HTTP 429: hız limiti (tekrar deneme sonrası)")

    @staticmethod
    def _is_reasoning(model: str) -> bool:
        m = model.lower().split("/")[-1]
        return m.startswith(("o1", "o3", "o4", "gpt-5")) or "gpt-oss" in m or m.startswith(("qwen3", "deepseek-r1"))

    @staticmethod
    def _retry_after(e: "urllib.error.HTTPError", body: str) -> Optional[float]:
        hdr = e.headers.get("retry-after") if e.headers else None
        try:
            if hdr:
                return float(hdr)
        except ValueError:
            pass
        m = re.search(r"try again in ([\d.]+)\s*(ms|s)", body, re.IGNORECASE)
        if m:
            v = float(m.group(1))
            return v / 1000 if m.group(2).lower() == "ms" else v
        m = re.search(r'"retryDelay":\s*"([\d.]+)s"', body)  # Gemini
        return float(m.group(1)) if m else None

    def _openai_once(self, model: str, system: str, user: str, json_mode: bool,
                     temperature: float, max_tokens: int) -> str:
        payload: Dict[str, Any] = {
            "model": model,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
        }
        short = model.lower().split("/")[-1]
        if short.startswith(("o1", "o3", "o4", "gpt-5")):  # OpenAI'nin kendi akıl yürütme modelleri
            payload["max_completion_tokens"] = max_tokens * 4
        elif self._is_reasoning(model):
            # Düşünme token'ları cevap bütçesini yemesin: ölçülü pay ekle, düşünmeyi kıs.
            # (Groq istenen max_tokens'ı dakikalık token kotasından düşer; ×4 gibi büyük paylar kotayı hızla bitirir.)
            payload["max_tokens"] = max_tokens + 400
            payload["temperature"] = temperature
            if "gpt-oss" in short and self.openai_reasoning != "off":
                payload["reasoning_effort"] = self.openai_reasoning
            if short.startswith("qwen3") and "groq.com" in self.openai_base:
                payload["reasoning_format"] = "hidden"
        else:
            payload["max_tokens"] = max_tokens
            payload["temperature"] = temperature
        if json_mode:
            payload["response_format"] = {"type": "json_object"}
        res = self._post(f"{self.openai_base}/chat/completions", payload,
                         {"Authorization": f"Bearer {self.openai_key}"})
        try:
            choice = res["choices"][0]
            text = choice["message"].get("content") or ""
        except (KeyError, IndexError, TypeError) as e:
            raise LLMError(f"Beklenmeyen OpenAI yanıtı: {str(res)[:200]}") from e
        text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL).strip()  # olası düşünce izi
        if not text:
            raise LLMError(f"Boş yanıt (finish_reason={choice.get('finish_reason')})")
        return text

    def _openai(self, system: str, user: str, json_mode: bool, temperature: float, max_tokens: int) -> str:
        models = [self.openai_model]
        if self.openai_fallback and self.openai_fallback != self.openai_model:
            models.append(self.openai_fallback)
        last: Optional[LLMError] = None
        for i, model in enumerate(models):
            try:
                return self._openai_once(model, system, user, json_mode, temperature, max_tokens)
            except LLMError as e:
                last = e
                transient = any(k in str(e) for k in ("HTTP 404", "HTTP 429", "HTTP 500", "HTTP 503",
                                                      "Bağlantı hatası", "Boş yanıt"))
                if i + 1 < len(models) and transient:
                    code = re.search(r"HTTP \d+|Bağlantı hatası|Boş yanıt", str(e))
                    log.warning("%s kullanılamadı (%s) → yedek model %s", model,
                                code.group(0) if code else "hata", models[i + 1])
                    continue
                raise
        raise last or LLMError("OpenAI uyumlu çağrı başarısız")

    def _thinking_for(self, model: str) -> Optional[Dict[str, Any]]:
        if self.gemini_thinking == "off" or model in self._no_thinking:
            return None
        level = self.gemini_thinking
        if level == "auto":
            if model.startswith(("gemini-1", "gemini-2.0")):
                return None
            if model.startswith("gemini-2.5"):
                return {"thinkingBudget": 0} if "flash" in model else None
            level = "minimal" if "lite" in model else "low"  # hız: sahnede bekleme olmasın
        return {"thinkingLevel": level}

    def _gemini_once(self, model: str, system: str, user: str, json_mode: bool,
                     temperature: float, max_tokens: int) -> str:
        gen: Dict[str, Any] = {"temperature": temperature, "maxOutputTokens": max(2048, max_tokens * 3)}
        if json_mode:
            gen["responseMimeType"] = "application/json"
        thinking = self._thinking_for(model)
        if thinking:
            gen["thinkingConfig"] = thinking
        payload = {
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": user}]}],
            "generationConfig": gen,
            # Rol yapma (sert baba, sinirli patron) gereksiz yere engellenmesin
            "safetySettings": [{"category": c, "threshold": "BLOCK_ONLY_HIGH"} for c in (
                "HARM_CATEGORY_HARASSMENT", "HARM_CATEGORY_HATE_SPEECH",
                "HARM_CATEGORY_SEXUALLY_EXPLICIT", "HARM_CATEGORY_DANGEROUS_CONTENT")],
        }
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        try:
            res = self._post(url, payload, {"x-goog-api-key": self.gemini_key})
        except LLMError as e:
            msg = str(e)
            if thinking and "HTTP 400" in msg and ("hinking" in msg or "INVALID_ARGUMENT" in msg):
                log.info("%s thinking ayarını desteklemiyor; ayarsız tekrar deneniyor.", model)
                self._no_thinking.add(model)
                return self._gemini_once(model, system, user, json_mode, temperature, max_tokens)
            raise
        try:
            cand = res["candidates"][0]
            parts = cand.get("content", {}).get("parts", [])
            text = "".join(p.get("text", "") for p in parts if not p.get("thought"))
        except (KeyError, IndexError, TypeError) as e:
            block = (res.get("promptFeedback") or {}).get("blockReason")
            raise LLMError(f"Gemini yanıt üretmedi ({block or str(res)[:160]})") from e
        if not text.strip():
            raise LLMError(f"Gemini boş yanıt döndü (finishReason={cand.get('finishReason')})")
        return text

    def _gemini(self, system: str, user: str, json_mode: bool, temperature: float, max_tokens: int) -> str:
        models = [self.gemini_model]
        if self.gemini_fallback and self.gemini_fallback != self.gemini_model:
            models.append(self.gemini_fallback)
        last: Optional[LLMError] = None
        for i, model in enumerate(models):
            try:
                return self._gemini_once(model, system, user, json_mode, temperature, max_tokens)
            except LLMError as e:
                last = e
                transient = any(k in str(e) for k in ("HTTP 503", "HTTP 429", "HTTP 404", "HTTP 500", "Bağlantı hatası"))
                if i + 1 < len(models) and transient:
                    code = re.search(r"HTTP \d+|Bağlantı hatası", str(e))
                    log.warning("%s kullanılamadı (%s) → yedek model %s", model,
                                code.group(0) if code else "hata", models[i + 1])
                    continue
                raise
        raise last or LLMError("Gemini çağrısı başarısız")


_client: Optional[LLMClient] = None


def get_llm() -> LLMClient:
    global _client
    if _client is None:
        _client = LLMClient()
    return _client


def format_transcript(gecmis: List[Any], karakter_adi: str, son: int = 12) -> str:
    lines = []
    for m in gecmis[-son:]:
        who = "Kullanıcı" if m.rol == "user" else karakter_adi
        lines.append(f"{who}: {m.metin}")
    return "\n".join(lines) if lines else "(henüz konuşma yok)"
