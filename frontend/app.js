/* Prova — arayüz mantığı (derleme gerektirmez) */
(() => {
  "use strict";

  const $ = (id) => document.getElementById(id);
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  // Değer → renk seviyesi. İkna: kiremit → kehribar → yeşil. Sabır: arduvaz → kiremit → bordo.
  const level = (kind, v) => kind === "ikna"
    ? (v >= 65 ? "lvl-high" : v >= 35 ? "lvl-mid" : "lvl-low")
    : (v > 60 ? "lvl-high" : v >= 30 ? "lvl-mid" : "lvl-low");
  const cssVar = (name) => getComputedStyle(document.documentElement).getPropertyValue(name).trim();
  const initials = (name) => String(name || "?").split(/\s+/).filter(Boolean).slice(0, 2)
    .map((w) => w[0].toLocaleUpperCase("tr")).join("");

  const state = {
    scenarios: [],
    scenario: null,
    sessionId: null,
    busy: false,
    ended: false,
    ikna: 0,
    sabir: 0,
    hintShown: false,
    met: [],
    redCounts: {},
    history: { ikna: [], sabir: [] },
    chart: null,
    reportChart: null,
  };

  // ------------------------------------------------------------------ API
  async function api(path, opts = {}) {
    const res = await fetch(path, {
      headers: { "Content-Type": "application/json" },
      ...opts,
      body: opts.body ? JSON.stringify(opts.body) : undefined,
    });
    if (!res.ok) {
      let msg = `Sunucu hatası (${res.status})`;
      try { const j = await res.json(); if (j.detail) msg = typeof j.detail === "string" ? j.detail : msg; } catch (_) {}
      throw new Error(msg);
    }
    return res.json();
  }

  function toast(msg) {
    const t = $("toast");
    t.textContent = msg;
    t.classList.remove("hidden");
    clearTimeout(toast._t);
    toast._t = setTimeout(() => t.classList.add("hidden"), 3800);
  }

  // ------------------------------------------------------------------ Başlangıç
  async function init() {
    const saved = localStorage.getItem("prova-theme");
    if (saved) document.documentElement.dataset.theme = saved;
    if (localStorage.getItem("prova-demo") === "off") document.body.classList.remove("demo-on");
    syncDemoAria();

    bindEvents();
    try {
      const [health, sc] = await Promise.all([api("/api/health"), api("/api/scenarios")]);
      const badge = $("modeBadge");
      badge.textContent = health.mock ? "MOCK · kural tabanlı" : `${health.provider} · ${health.model}`;
      badge.classList.add(health.mock ? "mock" : "live");
      state.scenarios = sc.senaryolar;
      $("scenarioSelect").innerHTML = sc.senaryolar
        .map((s) => `<option value="${s.id}">${esc(s.baslik)} — ${esc(s.alt_baslik)}</option>`).join("");
      $("scenarioSelect").value = sc.varsayilan;
      initChart();
      await newSession();
    } catch (e) {
      toast("Sunucuya bağlanılamadı: " + e.message);
    }
  }

  function bindEvents() {
    $("newBtn").addEventListener("click", () => newSession());
    $("scenarioSelect").addEventListener("change", () => newSession());
    $("themeBtn").addEventListener("click", () => {
      const next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
      document.documentElement.dataset.theme = next;
      localStorage.setItem("prova-theme", next);
      restyleCharts();
    });
    $("demoToggle").addEventListener("click", () => {
      document.body.classList.toggle("demo-on");
      localStorage.setItem("prova-demo", document.body.classList.contains("demo-on") ? "on" : "off");
      syncDemoAria();
    });
    $("composer").addEventListener("submit", (e) => { e.preventDefault(); send(); });
    const input = $("input");
    input.addEventListener("keydown", (e) => {
      if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); send(); }
    });
    input.addEventListener("input", autoGrow);
    $("modalClose").addEventListener("click", closeModal);
    $("reportModal").addEventListener("click", (e) => { if (e.target.id === "reportModal") closeModal(); });
    document.addEventListener("keydown", (e) => { if (e.key === "Escape") closeModal(); });
  }

  function syncDemoAria() {
    $("demoToggle").setAttribute("aria-expanded", document.body.classList.contains("demo-on"));
  }

  function autoGrow() {
    const el = $("input");
    el.style.height = "auto";
    el.style.height = Math.min(el.scrollHeight, 140) + "px";
  }

  // ------------------------------------------------------------------ Oturum
  async function newSession() {
    if (state.busy) return;
    closeModal();
    const sid = $("scenarioSelect").value;
    setBusy(true);
    try {
      const data = await api("/api/session", { method: "POST", body: { scenario_id: sid } });
      const sc = data.senaryo;
      Object.assign(state, {
        sessionId: data.session_id, scenario: sc, ended: false, met: [], redCounts: {}, hintShown: false,
        ikna: data.durum.ikna, sabir: data.durum.sabir,
        history: { ikna: [data.durum.ikna], sabir: [data.durum.sabir] },
      });

      $("avatarEmoji").textContent = initials(sc.karakter_adi);
      $("personaName").textContent = sc.karakter_adi;
      $("personaRole").textContent = sc.karakter_rolu;
      $("briefGoal").textContent = sc.hedef;
      $("briefCtx").textContent = sc.baglam;
      $("turnMax").textContent = sc.max_tur;
      $("turnNow").textContent = "0";
      $("goalMark").style.left = sc.basari_esigi + "%";
      $("goalText").textContent = `hedef ${sc.basari_esigi}`;

      renderCriteria();
      resetDemo();
      setPipeline(null, {});
      $("messages").innerHTML = "";
      addSystemNote(`Prova başladı · ${sc.baslik} · ${sc.max_tur} tur hakkın var`);
      if (sc.ipuclari?.length) addSystemNote("İpucu: " + sc.ipuclari.join(" · "));

      setGauge("ikna", data.durum.ikna, 0, true);
      setGauge("sabir", data.durum.sabir, 0, true);
      setLock(data.durum.ikna_tavani);
      setMood(data.acilis.ruh_hali, data.acilis.ruh_hali_etiket);
      updateChart();

      await sleep(250);
      await personaSays(data.acilis.metin, 500);
    } catch (e) {
      toast(e.message);
    } finally {
      setBusy(false);
      $("input").focus();
    }
  }

  async function send() {
    const input = $("input");
    const text = input.value.trim();
    if (!text || state.busy || !state.sessionId) return;
    if (state.ended) { toast("Prova bitti — karneye bak ya da Yeni Prova başlat."); return; }

    input.value = "";
    autoGrow();
    const userEl = addMessage("user", text);
    setBusy(true);
    const typing = addTyping();
    setPipeline("analyzer", {});
    const pipeTimer = animatePipelineWhileWaiting();
    const started = performance.now();

    try {
      const data = await api(`/api/session/${state.sessionId}/message`, { method: "POST", body: { text } });
      // Doğal his için minimum "yazıyor" süresi
      const elapsed = performance.now() - started;
      if (elapsed < 700) await sleep(700 - elapsed);
      clearInterval(pipeTimer);
      typing.remove();

      const t = data.turn;
      const m = t.motor;
      const d = data.durum;
      setPipeline("done", t.sureler_ms);
      annotateUser(userEl, t);

      // Göstergeler
      setGauge("ikna", d.ikna, m.ikna_delta);
      setGauge("sabir", d.sabir, m.sabir_delta);
      setLock(d.ikna_tavani);
      setMood(data.persona.ruh_hali, data.persona.ruh_hali_etiket);
      $("turnNow").textContent = d.tur;
      bump(document.querySelector(".turn-counter"));

      // Kriterler & kırmızı çizgiler
      state.met = d.karsilanan_kriterler;
      state.redCounts = d.kirmizi_sayaci || {};
      renderCriteria(m.kirmizi_cizgiler);

      // Demo paneli
      renderDemo(t);

      // Grafik
      state.history.ikna.push(d.ikna);
      state.history.sabir.push(d.sabir);
      updateChart();

      // Efektler
      const panel = $("chatPanel");
      if (m.kirmizi_cizgiler.length) {
        panel.classList.add("shake", "flash-red");
        setTimeout(() => panel.classList.remove("shake", "flash-red"), 900);
      } else if (m.yeni_kriterler.length) {
        panel.classList.add("flash-green");
        setTimeout(() => panel.classList.remove("flash-green"), 900);
      }

      await personaSays(data.persona.metin, 0, data.persona.ruh_hali === "sinirli");

      if (!data.bitti && !state.hintShown && state.met.length === state.scenario.zorunlu_kriterler.length) {
        state.hintShown = true;
        addSystemNote("Tüm endişeler giderildi. Şimdi güven veren bir kapanış cümlesi yeterli.", "hint");
      }

      if (data.bitti) {
        state.ended = true;
        const labels = { SUCCESS: "İkna oldu", FAIL: "Konuşma bitti", TIMEOUT: "Süre doldu" };
        addSystemNote(labels[d.durum] || d.durum_etiket, "end " + d.durum);
        const again = document.createElement("button");
        again.className = "btn btn-ghost system-note";
        again.textContent = "Karneyi aç";
        again.addEventListener("click", openReport);
        $("messages").appendChild(again);
        $("input").placeholder = "Prova bitti — Yeni Prova ile tekrar dene.";
        await sleep(1300);
        openReport();
      }
    } catch (e) {
      clearInterval(pipeTimer);
      typing.remove();
      setPipeline(null, {});
      toast(e.message);
      input.value = text;
    } finally {
      setBusy(false);
      if (!state.ended) input.focus();
    }
  }

  function setBusy(b) {
    state.busy = b;
    $("sendBtn").disabled = b || state.ended;
    $("input").disabled = b || state.ended;
    $("newBtn").disabled = b;
    $("scenarioSelect").disabled = b;
    if (!b && !state.ended) $("input").placeholder = "Ne söyleyeceksin? (Enter: gönder · Shift+Enter: yeni satır)";
  }

  // ------------------------------------------------------------------ Mesajlar
  function scrollBottom() {
    const box = $("messages");
    box.scrollTop = box.scrollHeight;
  }

  function addMessage(role, text, angry = false) {
    const el = document.createElement("div");
    el.className = `msg ${role}${angry ? " angry" : ""}`;
    const av = role === "persona" ? `<div class="mini-av">${esc(initials(state.scenario?.karakter_adi))}</div>` : "";
    el.innerHTML = `${av}<div><div class="bubble">${esc(text)}</div><div class="msg-meta"></div></div>`;
    $("messages").appendChild(el);
    scrollBottom();
    return el;
  }

  async function personaSays(text, delay = 0, angry = false) {
    if (delay) {
      const t = addTyping();
      await sleep(delay);
      t.remove();
    }
    $("avatar").classList.add("talking");
    addMessage("persona", text, angry);
    setTimeout(() => $("avatar").classList.remove("talking"), 900);
  }

  function addTyping() {
    const el = document.createElement("div");
    el.className = "msg persona typing";
    el.innerHTML = `<div class="mini-av">${esc(initials(state.scenario?.karakter_adi))}</div><div class="bubble"><i></i><i></i><i></i></div>`;
    $("messages").appendChild(el);
    scrollBottom();
    return el;
  }

  function addSystemNote(text, extra = "") {
    const el = document.createElement("div");
    el.className = "system-note " + extra;
    el.textContent = text;
    $("messages").appendChild(el);
    scrollBottom();
  }

  function deltaChip(label, v) {
    const cls = v > 0 ? "up" : v < 0 ? "down" : "";
    return `<span class="meta-chip ${cls}">${label} ${v > 0 ? "+" : ""}${v}</span>`;
  }

  function annotateUser(el, t) {
    const sc = state.scenario;
    const m = t.motor;
    const chips = [deltaChip("ikna", m.ikna_delta), deltaChip("sabır", m.sabir_delta)];
    m.yeni_kriterler.forEach((k) => {
      const c = sc.zorunlu_kriterler.find((x) => x.id === k);
      chips.push(`<span class="meta-chip crit">✓ ${esc(c ? c.etiket : k)}</span>`);
    });
    m.kirmizi_cizgiler.forEach((r) => {
      const c = sc.kirmizi_cizgiler.find((x) => x.id === r);
      chips.push(`<span class="meta-chip red">× ${esc(c ? c.etiket : r)}</span>`);
    });
    chips.push(`<span class="meta-chip demo-only">${esc(t.analiz.taktik)}</span>`);
    el.querySelector(".msg-meta").innerHTML = chips.join("");
    scrollBottom();
  }

  // ------------------------------------------------------------------ Göstergeler
  function setGauge(kind, value, delta, instant = false) {
    const fill = $(kind + "Fill");
    const lvl = level(kind, value);
    fill.style.width = value + "%";
    fill.className = "bar-fill " + lvl;
    $(kind + "Val").className = lvl;
    tweenNumber($(kind + "Val"), instant ? value : state[kind], value, instant ? 0 : 900);
    state[kind] = value;
    if (!instant) floatDelta($(kind + "Deltas"), delta);
  }

  function tweenNumber(el, from, to, ms) {
    if (!ms) { el.textContent = to; return; }
    const start = performance.now();
    const step = (now) => {
      const p = Math.min(1, (now - start) / ms);
      const eased = 1 - Math.pow(1 - p, 3);
      el.textContent = Math.round(from + (to - from) * eased);
      if (p < 1) requestAnimationFrame(step);
    };
    requestAnimationFrame(step);
  }

  function floatDelta(layer, delta) {
    const b = document.createElement("span");
    b.className = "delta-float " + (delta > 0 ? "up" : delta < 0 ? "down" : "zero");
    b.textContent = (delta > 0 ? "+" : delta === 0 ? "±" : "") + delta;
    layer.appendChild(b);
    setTimeout(() => b.remove(), 2300);
  }

  function setLock(cap) {
    const mark = $("lockMark");
    const goal = state.scenario?.basari_esigi ?? 80;
    if (cap >= 100 || cap >= goal) { mark.classList.add("hidden"); return; }
    mark.classList.remove("hidden");
    mark.style.left = cap + "%";
    mark.querySelector("span").textContent = `KİLİT ${cap}`;
    mark.title = `Gizli kilit: bir endişe giderilmeden ikna ${cap}'i geçemez`;
  }

  function setMood(key, label) {
    const pill = $("moodPill");
    pill.className = "mood-pill " + key;
    pill.textContent = label;
    const ring = { dinliyor: "var(--slate)", supheci: "var(--amber)", sinirli: "var(--bordo)" }[key] || "var(--slate)";
    $("avatar").style.setProperty("--ring", ring);
  }

  function bump(el) {
    if (!el) return;
    el.classList.remove("bump");
    void el.offsetWidth;
    el.classList.add("bump");
  }

  function renderCriteria(flashRed = []) {
    const sc = state.scenario;
    if (!sc) return;
    $("criteriaList").innerHTML = sc.zorunlu_kriterler.map((k) => `
      <li class="${state.met.includes(k.id) ? "met" : ""}">
        <span class="box">✓</span>
        <span><span class="lbl">${esc(k.etiket)}</span><span class="desc">${esc(k.aciklama)}</span></span>
      </li>`).join("");
    $("redList").innerHTML = sc.kirmizi_cizgiler.map((r) => {
      const n = state.redCounts[r.id] || 0;
      return `<li class="${n ? "hit" : ""} ${flashRed.includes(r.id) ? "flash" : ""}" title="${esc(r.aciklama)}">
        <span class="mark">×</span><span>${esc(r.etiket)}</span><span class="cnt">${n}</span></li>`;
    }).join("");
  }

  // ------------------------------------------------------------------ Pipeline
  const STEPS = ["analyzer", "engine", "persona"];
  function setPipeline(active, ms) {
    document.querySelectorAll(".pipe-step").forEach((el) => {
      const s = el.dataset.step;
      el.classList.toggle("active", active === s);
      el.classList.toggle("done", active === "done");
    });
    const fmt = (v) => (v == null ? "—" : v < 1 ? "<1 ms" : v + " ms");
    $("msAnalyzer").textContent = fmt(ms.analyzer);
    $("msEngine").textContent = fmt(ms.engine);
    $("msPersona").textContent = fmt(ms.persona);
  }
  function animatePipelineWhileWaiting() {
    // Görsel gösterge: sunucu adımları sırayla yürütür; burada bekleme sırasında akışı vurgular.
    let i = 0;
    return setInterval(() => { i = Math.min(i + 1, STEPS.length - 1); setPipeline(STEPS[i], {}); }, 650);
  }

  // ------------------------------------------------------------------ Demo paneli
  function resetDemo() {
    $("ivText").textContent = "Karakter henüz bir şey düşünmedi…";
    $("uslupChip").textContent = "—";
    $("taktikChip").textContent = "—";
    $("kaynakChip").textContent = "—";
    $("uslupChip").className = "chip";
    $("reasonText").textContent = "";
    $("deltaCompare").innerHTML = "";
    $("engineLogs").innerHTML = `<li class="muted">Henüz kural tetiklenmedi.</li>`;
  }

  function renderDemo(t) {
    const a = t.analiz, m = t.motor;
    const iv = $("ivText");
    iv.textContent = `“${a.ic_ses || "…"}”`;
    iv.classList.remove("fresh"); void iv.offsetWidth; iv.classList.add("fresh");

    const bad = ["agresif", "pasif-agresif", "yalvaran", "kaçamak"].includes(a.uslup);
    const good = ["saygılı", "mantıklı", "samimi"].includes(a.uslup);
    $("uslupChip").className = "chip " + (bad ? "bad" : good ? "good" : "");
    $("uslupChip").textContent = a.uslup;
    $("taktikChip").textContent = a.taktik;
    $("kaynakChip").textContent = { llm: "LLM", mock: "Kural", fallback: "Yedek" }[a.kaynak] || a.kaynak;
    $("reasonText").textContent = a.gerekce;

    const fmt = (v) => (v > 0 ? "+" : "") + v;
    const cmp = (k, raw, applied) => `
      <div class="dc-box"><div class="k">${k} · Yargıç → Motor</div>
      <div class="v">${raw !== applied ? `<s>${fmt(raw)}</s>` : ""}${fmt(applied)}</div></div>`;
    $("deltaCompare").innerHTML = cmp("İkna", m.ham_ikna_delta, m.ikna_delta) + cmp("Sabır", m.ham_sabir_delta, m.sabir_delta);

    $("engineLogs").innerHTML = m.loglar.length
      ? m.loglar.map((l) => `<li>${esc(l)}</li>`).join("")
      : `<li class="muted">Tur ${t.tur}: Yargıç önerisi olduğu gibi uygulandı.</li>`;
  }

  // ------------------------------------------------------------------ Grafik
  function chartColors() {
    return {
      grid: cssVar("--border"), text: cssVar("--muted"), ink: cssVar("--text"),
      ikna: cssVar("--green"), sabir: cssVar("--terra"), font: cssVar("--sans"),
    };
  }
  const alpha = (hex, a) => {
    const h = hex.replace("#", "");
    if (h.length !== 6) return hex;
    const n = parseInt(h, 16);
    return `rgba(${n >> 16}, ${(n >> 8) & 255}, ${n & 255}, ${a})`;
  };

  function chartConfig(ikna, sabir, goal) {
    const c = chartColors();
    const labels = ikna.map((_, i) => (i === 0 ? "Başla" : "T" + i));
    return {
      type: "line",
      data: {
        labels,
        datasets: [
          { label: "İkna", data: ikna, borderColor: c.ikna, backgroundColor: alpha(c.ikna, 0.08), pointBackgroundColor: c.ikna, fill: true, tension: 0.25, pointRadius: 3.5, pointHoverRadius: 5, borderWidth: 2.5 },
          { label: "Sabır", data: sabir, borderColor: c.sabir, backgroundColor: "transparent", pointBackgroundColor: c.sabir, fill: false, tension: 0.25, pointRadius: 3.5, pointHoverRadius: 5, borderWidth: 2.5 },
          { label: "Hedef", data: labels.map(() => goal), borderColor: c.ink, borderDash: [4, 4], pointRadius: 0, borderWidth: 1, fill: false },
        ],
      },
      options: {
        responsive: true, maintainAspectRatio: false, animation: { duration: 700 },
        interaction: { mode: "index", intersect: false },
        plugins: { legend: { labels: { color: c.text, boxWidth: 14, boxHeight: 2, font: { family: c.font, size: 13, weight: "600" } } } },
        scales: {
          y: { min: 0, max: 100, ticks: { color: c.text, stepSize: 20, font: { family: c.font, size: 12 } }, grid: { color: c.grid }, border: { display: false } },
          x: { ticks: { color: c.text, font: { family: c.font, size: 12 } }, grid: { display: false }, border: { color: c.grid } },
        },
      },
    };
  }

  function initChart() {
    if (!window.Chart) {
      $("liveChart").classList.add("hidden");
      $("chartFallback").classList.remove("hidden");
      return;
    }
    state.chart = new Chart($("liveChart"), chartConfig([0], [0], 80));
  }

  function updateChart() {
    if (!state.chart) return;
    const cfg = chartConfig(state.history.ikna, state.history.sabir, state.scenario?.basari_esigi ?? 80);
    state.chart.data = cfg.data;
    state.chart.update();
  }

  function restyleCharts() {
    if (state.chart) { const d = state.chart.data; state.chart.destroy(); state.chart = new Chart($("liveChart"), chartConfig(d.datasets[0].data, d.datasets[1].data, state.scenario?.basari_esigi ?? 80)); }
  }

  // ------------------------------------------------------------------ Karne
  function closeModal() {
    $("reportModal").classList.add("hidden");
  }

  async function openReport() {
    $("reportModal").classList.remove("hidden");
    $("reportLoading").classList.remove("hidden");
    $("reportBody").classList.add("hidden");
    try {
      const r = await api(`/api/session/${state.sessionId}/report`);
      renderReport(r);
    } catch (e) {
      $("reportLoading").innerHTML = `<p>Karne alınamadı: ${esc(e.message)}</p>`;
    }
  }

  function renderReport(r) {
    const sc = state.scenario;
    const st = r.istatistik;
    const titles = { SUCCESS: "Tebrikler, ikna ettin!", FAIL: "Bu sefer olmadı.", TIMEOUT: "Yaklaştın ama süre doldu." };
    const ringColor = cssVar(r.genel_puan >= 70 ? "--green" : r.genel_puan >= 45 ? "--amber" : "--terra");
    const C = 2 * Math.PI * 56;

    const hamle = (h, cls, title) => h ? `
      <div class="r-box ${cls}">
        <h3>${title} <span class="etki">Tur ${h.tur} · ${esc(h.etki)}</span></h3>
        <blockquote>“${esc(h.mesaj)}”</blockquote>
        <p>${esc(h.neden)}</p>
      </div>` : "";

    const body = $("reportBody");
    body.innerHTML = `
      <div class="r-hero">
        <div>
          <span class="r-badge ${r.sonuc}">${esc(sc.baslik)} · ${esc(r.sonuc_etiket)}</span>
          <h2>${titles[r.sonuc] || "Prova karnesi"}</h2>
          <p>${esc(r.ozet)}</p>
        </div>
        <div class="score-ring">
          <svg width="140" height="140" viewBox="0 0 132 132">
            <circle cx="66" cy="66" r="56" fill="none" stroke="var(--border)" stroke-width="8"/>
            <circle id="ringArc" cx="66" cy="66" r="56" fill="none" stroke="${ringColor}" stroke-width="8"
              stroke-linecap="butt" stroke-dasharray="${C}" stroke-dashoffset="${C}"/>
          </svg>
          <div class="num"><div><b id="scoreNum">0</b><span>/100 · ${esc(r.harf_notu)}</span></div></div>
        </div>
      </div>

      <div class="r-stats">
        <div class="r-stat"><div class="k eyebrow">Tur</div><div class="v">${st.tur}/${st.max_tur}</div></div>
        <div class="r-stat"><div class="k eyebrow">Endişe giderildi</div><div class="v">${st.karsilanan}/${st.toplam_kriter}</div></div>
        <div class="r-stat"><div class="k eyebrow">Kırmızı çizgi</div><div class="v" style="color:${st.kirmizi_cizgi_sayisi ? "var(--bordo)" : "var(--green)"}">${st.kirmizi_cizgi_sayisi}</div></div>
        <div class="r-stat"><div class="k eyebrow">Son ikna / sabır</div><div class="v">${st.son_ikna} / ${st.son_sabir}</div></div>
      </div>

      <div class="r-grid">
        <div class="r-box"><h3>Konuşmanın seyri</h3><div class="r-chart"><canvas id="reportChart"></canvas></div></div>
        <div class="r-box"><h3>Kırılma noktaları</h3>
          <div class="timeline">${r.kirilma_noktalari.length ? r.kirilma_noktalari.map((k) => `
            <div class="tl-item"><div class="tl-tur">TUR ${k.tur}</div>
              <div><b>${esc(k.baslik)} ${k.etki ? `<span class="etki">${esc(k.etki)}</span>` : ""}</b><p>${esc(k.aciklama)}</p></div></div>`).join("")
            : `<p class="muted">Belirgin bir kırılma yaşanmadı — konuşma dengeli ilerledi.</p>`}
          </div>
        </div>
      </div>

      <div class="r-grid">
        ${hamle(r.en_iyi_hamle, "best", "En iyi hamle")}
        ${hamle(r.en_kotu_hamle, "worst", "En zayıf hamle")}
      </div>

      <div class="r-grid">
        <div class="r-box"><h3>Güçlü yönler</h3><ul>${r.guclu_yonler.map((x) => `<li>${esc(x)}</li>`).join("")}</ul></div>
        <div class="r-box"><h3>Gelişim alanları</h3><ul>${r.zayif_yonler.map((x) => `<li>${esc(x)}</li>`).join("")}</ul></div>
      </div>

      <div class="r-box">
        <h3>Şöyle deseydin daha iyi olurdu</h3>
        <div class="alt-list">${r.alternatif_cumleler.map((a) => `
          <div class="alt">
            ${a.orijinal ? `<div class="orig">Tur ${a.tur}: “${esc(a.orijinal)}”</div>` : `<div class="eyebrow" style="margin-bottom:6px">Eksik kalan endişe için</div>`}
            <div class="better">${esc(a.oneri)}</div>
            ${a.neden ? `<div class="why">${esc(a.neden)}</div>` : ""}
          </div>`).join("") || `<p class="muted">Öneri yok.</p>`}
        </div>
      </div>

      <div class="r-actions">
        <span class="r-source">Karne kaynağı: ${{ llm: "Koç ajan (LLM)", mock: "Kural tabanlı koç", fallback: "Yedek koç" }[r.kaynak] || r.kaynak} · Puan deterministik hesaplanır</span>
        <button class="btn btn-ghost" id="rClose">Sohbete Dön</button>
        <button class="btn btn-primary" id="rRetry">${esc(sc.baslik)} · Tekrar dene</button>
      </div>`;

    $("reportLoading").classList.add("hidden");
    body.classList.remove("hidden");
    $("rClose").addEventListener("click", closeModal);
    $("rRetry").addEventListener("click", () => newSession());

    requestAnimationFrame(() => {
      $("ringArc").style.strokeDashoffset = C * (1 - r.genel_puan / 100);
      tweenNumber($("scoreNum"), 0, r.genel_puan, 1400);
    });

    if (window.Chart) {
      if (state.reportChart) state.reportChart.destroy();
      state.reportChart = new Chart($("reportChart"), chartConfig(r.grafik.ikna, r.grafik.sabir, sc.basari_esigi));
    }
  }

  document.addEventListener("DOMContentLoaded", init);
})();
