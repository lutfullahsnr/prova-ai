"""Prova — FastAPI uygulaması.

Her kullanıcı mesajında çalışan çok ajanlı pipeline:

    Kullanıcı ─▶ [1] Analyzer (Yargıç, JSON) ─▶ [2] State Engine (deterministik)
              ─▶ [3] Persona (Karakter) ─▶ Arayüz
    Oturum bitince: [4] Coach (Karne)

Çalıştırma (proje kökünden):  uvicorn backend.main:app --reload
                         veya:  python -m backend.main
"""
from __future__ import annotations

import logging
import os
import sys
import threading
import time
from pathlib import Path
from typing import Dict

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .agents import analyzer, coach, persona
from .models import ChatMessage, CreateSessionRequest, Durum, MessageRequest, Session, Turn
from .scenarios import SENARYOLAR, get_scenario, list_scenarios
from .services.llm_client import get_llm
from .state_engine import apply_turn, mood, snapshot

for _stream in (sys.stdout, sys.stderr):  # Windows konsolunda (cp1254) Türkçe/oklar bozulmasın
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s: %(message)s")
log = logging.getLogger("prova")

ROOT = Path(__file__).resolve().parents[1]
FRONTEND = ROOT / "frontend"
SESSION_TTL = 3 * 60 * 60

app = FastAPI(title="Prova — Zor Konuşma Simülatörü", version="1.0.0")
_sessions: Dict[str, Session] = {}
_lock = threading.Lock()                      # oturum sözlüğü için
_session_locks: Dict[str, threading.Lock] = {}  # aynı oturuma eşzamanlı mesajı engeller


def _get_session(sid: str) -> Session:
    s = _sessions.get(sid)
    if not s:
        raise HTTPException(404, "Oturum bulunamadı. Yeni bir prova başlatın.")
    return s


def _cleanup() -> None:
    now = time.time()
    for sid in [k for k, v in _sessions.items() if now - v.olusturma > SESSION_TTL]:
        _sessions.pop(sid, None)
        _session_locks.pop(sid, None)


# ---------------------------------------------------------------------------
# API
# ---------------------------------------------------------------------------
@app.get("/api/health")
def health():
    llm = get_llm()
    return {"ok": True, **llm.info(), "mock": llm.is_mock, "aktif_oturum": len(_sessions)}


@app.get("/api/scenarios")
def scenarios():
    return {"senaryolar": list_scenarios(), "varsayilan": "sert_baba"}


@app.post("/api/session")
def create_session(req: CreateSessionRequest):
    if req.scenario_id not in SENARYOLAR:
        raise HTTPException(400, f"Bilinmeyen senaryo: {req.scenario_id}")
    sc = get_scenario(req.scenario_id)
    s = Session(senaryo_id=sc.id, ikna=sc.baslangic_ikna, sabir=sc.baslangic_sabir)
    s.gecmis.append(ChatMessage(rol="persona", metin=sc.acilis))
    with _lock:
        _cleanup()
        _sessions[s.id] = s
        _session_locks[s.id] = threading.Lock()
    mkey, mlabel = mood(s.sabir)
    return {
        "session_id": s.id,
        "senaryo": sc.public(),
        "acilis": {"metin": sc.acilis, "ruh_hali": mkey, "ruh_hali_etiket": mlabel},
        "durum": snapshot(s, sc),
    }


@app.post("/api/session/{sid}/message")
def send_message(sid: str, req: MessageRequest):
    s = _get_session(sid)
    if s.durum != Durum.ACTIVE:
        raise HTTPException(409, "Bu prova bitti. Karneye bakın ya da yeni prova başlatın.")
    text = req.text.strip()
    if not text:
        raise HTTPException(400, "Boş mesaj gönderilemez.")
    sc = get_scenario(s.senaryo_id)
    llm = get_llm()

    lock = _session_locks.setdefault(sid, threading.Lock())
    if not lock.acquire(blocking=False):
        raise HTTPException(429, "Önceki mesaj hâlâ işleniyor.")
    try:
        if s.durum != Durum.ACTIVE:
            raise HTTPException(409, "Bu prova bitti.")
        t0 = time.perf_counter()
        analysis = analyzer.analyze(llm, sc, s, text)                 # [1] Yargıç
        t1 = time.perf_counter()
        motor = apply_turn(s, sc, analysis, text)                     # [2] Durum makinesi
        t2 = time.perf_counter()
        reply = persona.respond(llm, sc, s, text, analysis, motor)    # [3] Karakter
        t3 = time.perf_counter()

        s.gecmis.append(ChatMessage(rol="user", metin=text))
        s.gecmis.append(ChatMessage(rol="persona", metin=reply.metin))
        turn = Turn(
            tur=s.tur, kullanici=text, karakter=reply.metin, analiz=analysis, motor=motor,
            ruh_hali=reply.ruh_hali,
            sureler_ms={"analyzer": round((t1 - t0) * 1000), "engine": max(1, round((t2 - t1) * 1000)),
                        "persona": round((t3 - t2) * 1000)},
        )
        s.turlar.append(turn)
    finally:
        lock.release()

    log.info("[%s] tur %d | ikna %+d→%d sabır %+d→%d | %s", s.id, s.tur, motor.ikna_delta, motor.ikna,
             motor.sabir_delta, motor.sabir, s.durum.value)
    return {
        "turn": turn.model_dump(mode="json"),
        "persona": reply.model_dump(),
        "durum": snapshot(s, sc),
        "bitti": s.durum != Durum.ACTIVE,
    }


@app.get("/api/session/{sid}/report")
def report(sid: str):
    s = _get_session(sid)
    if s.durum == Durum.ACTIVE:
        raise HTTPException(409, "Prova henüz bitmedi.")
    if s.rapor is None:
        s.rapor = coach.build_report(get_llm(), get_scenario(s.senaryo_id), s)  # [4] Koç
    return s.rapor.model_dump(mode="json")


@app.get("/api/session/{sid}")
def session_state(sid: str):
    s = _get_session(sid)
    sc = get_scenario(s.senaryo_id)
    return {"durum": snapshot(s, sc), "turlar": [t.model_dump(mode="json") for t in s.turlar]}


# ---------------------------------------------------------------------------
# Statik arayüz
# ---------------------------------------------------------------------------
@app.get("/", include_in_schema=False)
def index():
    return FileResponse(FRONTEND / "index.html")


app.mount("/", StaticFiles(directory=FRONTEND), name="frontend")


if __name__ == "__main__":
    import uvicorn

    port = int(os.getenv("PORT", "8000"))
    print(f"\n  Prova çalışıyor → http://localhost:{port}   (LLM: {get_llm().info()})\n")
    uvicorn.run("backend.main:app", host="0.0.0.0", port=port, reload=False)
