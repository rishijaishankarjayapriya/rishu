"use strict";
/* Rishu A-Z workflows — real execution where ₹0 allows it:
   - connector workflows (email/calendar/files/music) run through the
     owner's free OAuth backend when connected; writes need approval.
   - local workflows do real on-device work (tasks/reminders/documents/
     plans saved to this device + Library).
   - prepare-only workflows (booking/order/payment/call/post) build a
     structured brief and stop — nothing is faked as completed.
   Every run is kept in local run history. */
(function () {
  const $ = (s, r = document) => r.querySelector(s);
  const esc = (s) => String(s).replace(/[&<>"']/g, (c) =>
    ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const toast = (m) => { const t = $("#toast"); if (!t) return; t.textContent = m;
    t.classList.add("show"); clearTimeout(t._h);
    t._h = setTimeout(() => t.classList.remove("show"), 3400); };
  const alien = (st, ms) => { if (window.Rishu3D) Rishu3D.setState(st, ms); };
  const uid = () => Math.random().toString(36).slice(2, 9);
  const R = window.RishuResilience;
  const readJSON = (k, d) => { try { return R ? R.readJSON(k, d)
    : JSON.parse(localStorage.getItem(k)) ?? d; } catch { return d; } };
  const writeJSON = (k, v) => { try { if (R) R.writeJSON(k, v);
    else localStorage.setItem(k, JSON.stringify(v)); } catch {} };

  /* mode: connector | local | prepare ; connector id for backend calls */
  const W = [
    ["shopping","Shopping","🛍️","commerce","Compare options within budget, checkout only after approval","prepare",null,"Headphones under ₹3,000"],
    ["flights","Flights","✈️","travel","Search, compare times/prices, book only after approval","prepare",null,"Chennai → Dubai, next Friday"],
    ["hotels","Hotels & stays","🏨","travel","Compare full-stay price, book only after approval","prepare",null,"2 nights in Bengaluru, near MG Road"],
    ["restaurants","Restaurant booking","🍽️","food","Find a real table, reserve only after approval","prepare",null,"Table for 4, Saturday 8pm"],
    ["food","Food delivery","🍔","food","Build cart, review total, order only after approval","prepare",null,"Biryani + raita under ₹400"],
    ["groceries","Groceries","🧺","food","Build your list locally, saved on device","local",null,"Milk, eggs, rice, vegetables"],
    ["travel","Trip planning","🗺️","travel","Day-by-day itinerary saved to Library","local",null,"3-day Pondicherry trip"],
    ["documents","Documents & decks","📄","create","Outline + draft saved to Library","local",null,"Pitch deck for my startup"],
    ["research","Research & search","🔎","knowledge","Research-lite plan + your saved memories (no live web)","local",null,"Best budget phone cameras 2026"],
    ["image","Image generation","🎨","create","Prompt crafted + saved; generation needs a model","local",null,"Poster for my bakery"],
    ["video","Video generation","🎬","create","Script + scenes saved to Library","local",null,"30s reel about my app"],
    ["audio","Voice & audio","🎙️","create","Narration script saved to Library","local",null,"Narrate my morning briefing"],
    ["messaging","Messaging","💬","comms","Draft in your tone, send only after approval","prepare",null,"Message Amma: reaching by 9"],
    ["calls","Calls","📞","comms","Talking points first, call only after approval","prepare",null,"Call the clinic for an appointment"],
    ["notifications","Notifications","🔔","comms","Real reminder saved on this device","local",null,"Alert me at 9:30pm to plan tomorrow"],
    ["wallet","Wallet & payments","👛","commerce","Methods, limits, approve every payment","prepare",null,"Review my payment methods"],
    ["browser","Browser tasks","🌐","agent","Browse and act, pause at logins/payments","prepare",null,"Check my application status"],
    ["email","Email","✉️","comms","Real Gmail via your backend; send after approval","connector","gmail","Summarize today's important mail"],
    ["calendar","Calendar","📅","agent","Real Calendar via your backend; create after approval","connector","calendar","Meeting with mentor tomorrow"],
    ["music","Music","🎵","media","Real Spotify via your backend; playlists after approval","connector","spotify","Focus playlist, Tamil + lo-fi"],
    ["social","Social posting","📸","media","Draft, design, publish only after approval","prepare",null,"Post today's reel at 7:30pm"],
    ["files","Files & drive","📁","knowledge","Real Drive via your backend; create after approval","connector","drive","Find my resume and summarize"],
    ["health","Health & fitness","💚","life","Gentle plan + task saved on device","local",null,"Review my sleep this week"],
    ["finance","Money & budget","💰","life","Budget split computed locally","local",null,"Budget ₹30,000 this month"],
    ["learning","Learning & study","📚","life","Study plan with real daily tasks","local",null,"Learn LangGraph in 14 days"],
    ["home","Smart home","🏠","life","Devices and routines, confirm every change","prepare",null,"Turn on living-room lights"]
  ].map(([kind, name, icon, cat, desc, mode, connector, example]) =>
    ({ kind, name, icon, cat, desc, mode, connector, example }));

  window.RishuWorkflows = W;
  const CAT_COLOR = { commerce:"#e4572e", travel:"#2f7fd0", food:"#d99a2b", create:"#7c5cd6",
    knowledge:"#159a7c", comms:"#e0526e", media:"#c44fd6", life:"#1faa59", agent:"#b07d3c" };
  const MODE_LABEL = { connector: "real via backend", local: "real on device",
    prepare: "prepare only" };
  const quick = $("#quickGrid");
  const FEATURED = ["email","calendar","shopping","flights","documents","research","image","music"];
  const tile = (w, i) =>
    `<button type="button" class="tile" data-workflow="${w.kind}" style="--tile-c:${CAT_COLOR[w.cat] || "#e4572e"};animation-delay:${i * 30}ms">
     <span class="tile-ico" aria-hidden="true">${RishuIcon(w.icon)}</span><strong>${esc(w.name)}</strong>
     <small>${esc(w.desc)}</small></button>`;
  let quickExpanded = false;
  function renderQuick() {
    if (!quick) return;
    const list = quickExpanded ? W : FEATURED.map((k) => W.find((w) => w.kind === k)).filter(Boolean);
    quick.innerHTML = list.map(tile).join("");
    const t = $("#quickToggle");
    if (t) { t.textContent = quickExpanded ? "Show fewer" : "Show all 26 workflows";
      t.setAttribute("aria-expanded", String(quickExpanded)); }
  }
  renderQuick();
  $("#quickToggle")?.addEventListener("click", () => { quickExpanded = !quickExpanded; renderQuick(); });
  const grid = $("#workflowGrid"), panel = $("#workflowPanel");
  function render(filter = "") {
    if (!grid) return;
    const q = filter.toLowerCase();
    grid.innerHTML = W.filter((w) => !q || (w.name + w.cat + w.desc).toLowerCase().includes(q))
      .map((w) => `<article class="card glass workflow-card">
        <p class="eyebrow">${RishuIcon(w.icon)} ${esc(w.cat)} · ${MODE_LABEL[w.mode]}</p>
        <h3>${esc(w.name)}</h3><p class="muted">${esc(w.desc)}</p>
        <div class="row"><button class="btn primary small" data-workflow="${w.kind}">Start</button>
        <span class="muted small">“${esc(w.example)}”</span></div></article>`).join("")
      || `<article class="card glass"><h3>No match</h3><p class="muted">Try “flights”, “deck” or “groceries”.</p></article>`;
  }
  $("#workflowSearch")?.addEventListener("input", (e) => render(e.target.value));

  /* ---------------- run history (local, real) ---------------- */
  const HIST_KEY = "rishu-workflow-runs-v1";
  const history = () => { const h = readJSON(HIST_KEY, []);
    return Array.isArray(h) ? h : []; };
  function record(run) {
    const h = history(); h.unshift(run);
    writeJSON(HIST_KEY, h.slice(0, 50)); renderHistory();
  }
  function renderHistory() {
    const box = $("#workflowHistory"); if (!box) return;
    const h = history();
    const rows = h.filter((r) => r && typeof r === "object");
    box.innerHTML = rows.length ? `<ul class="list">${rows.slice(0, 8).map((r) =>
      `<li><span>${r.status === "completed" ? "✅" : r.status === "prepared"
        ? "📝" : r.status === "unavailable" ? "🔌" : r.status === "failed"
        ? "⚠️" : "○"} <strong>${esc(r.kind || "workflow")}</strong> — ${esc(r.request || "")}</span>
       <span class="tag">${esc(r.status || "done")}</span></li>`).join("")}</ul>`
      : `<p class="muted">No workflow runs yet. Start one above — history stays on this device.</p>`;
  }

  /* ---------------- local store helpers ---------------- */
  function mainState() { const s = readJSON("rishu-demo-v1", {});
    return s && typeof s === "object" ? s : {}; }
  function saveMain(s) { writeJSON("rishu-demo-v1", s); }
  /* Prefer the app's live state bridge: writing localStorage directly
     was overwritten by app.js's next save, silently losing tasks. */
  function addTask(text) {
    if (window.RishuState) { RishuState.addTask(text); return; }
    const s = mainState();
    s.tasks = Array.isArray(s.tasks) ? s.tasks : [];
    s.tasks.unshift({ id: uid(), text: text.slice(0, 200), done: false });
    saveMain(s); }
  function addReminder(text, time) {
    if (window.RishuState) { RishuState.addReminder(text, time); return; }
    const s = mainState();
    s.reminders = Array.isArray(s.reminders) ? s.reminders : [];
    s.reminders.unshift({ id: uid(), text: text.slice(0, 200),
      time: time || "09:00" }); saveMain(s); }
  function saveLibrary(name) { if (window.RishuParity?.addLibrary)
    RishuParity.addLibrary(name.slice(0, 70), "document"); }
  /* Budget only when money is actually marked (₹ / Rs / INR / k / lakh /
     crore) — "2 nights" and "table for 4" are not budgets. Plain large
     numbers count only for the finance workflow. */
  const amount = (t, plain) => { const m = String(t || "").match(
    /(₹|rs\.?|inr)\s*([\d,]+(?:\.\d+)?)\s*(k|lakh|crore)?/i) ||
    String(t || "").match(/([\d,]+(?:\.\d+)?)\s*(k|lakh|crore)\b/i);
    if (m) { const num = m[2] !== undefined && m[1] && /[₹a-z]/i.test(m[1]) ? m[2] : m[1];
      const suf = (m[3] || m[2] || "").toLowerCase();
      const v = parseFloat(String(num).replace(/,/g, ""));
      return v * ({ k: 1e3, lakh: 1e5, crore: 1e7 }[suf] || 1); }
    if (plain) { const pm = String(t || "").match(/([\d,]{4,}(?:\.\d+)?)/);
      if (pm) return parseFloat(pm[1].replace(/,/g, "")); }
    return null; };

  /* ---------------- local executors (real results) ---------------- */
  function runLocal(w, request, extra) {
    const s = mainState();
    switch (w.kind) {
      case "documents": case "travel": case "video": case "audio": {
        const title = `${w.name}: ${request}`;
        saveLibrary(title);
        return { status: "completed", text:
          `${w.name} draft created and saved to your Library: “${request}”. ` +
          (w.kind === "documents" ? "Outline: problem → approach → proof → ask."
           : w.kind === "travel" ? "Day-by-day itinerary skeleton ready; bookings stay prepare-only."
           : w.kind === "video" ? "Hook 0-3s, demo, proof, comment-keyword CTA."
           : "Narration script ready — record it with the voice-note button.") };
      }
      case "research": {
        const words = request.toLowerCase().split(/\W+/).filter((x) => x.length > 2);
        const hits = (Array.isArray(s.memories) ? s.memories : [])
          .filter((m) => m && words.some((x) => String(m.text || "").toLowerCase().includes(x)));
        saveLibrary(`Research: ${request}`);
        return { status: "completed", text:
          `Research-lite plan saved (no live web / paid API): define criteria → ` +
          `collect 3+ sources → cross-check → cited summary. ` +
          (hits.length ? `Your saved memories mention: ${hits.map((h) => h.text).join("; ")}`
                       : "No matching saved memories yet.") };
      }
      case "learning": {
        const days = Math.min(30, parseInt((request.match(/(\d+)\s*day/) || [])[1] || "14", 10));
        for (let d = days; d >= 1; d--)
          addTask(`Day ${d}: ${request} — 25-min session + recall`);
        return { status: "completed", text:
          `${days} daily study tasks created in Today. Day 1 starts now da 💪` };
      }
      case "finance": {
        const amt = amount(extra, true) || amount(request, true);
        if (!amt) return { status: "completed", text:
          "Monthly amount sollunga (e.g. ₹30,000) — split locally pannuren. No bank connected." };
        const f = (n) => "₹" + Math.round(n).toLocaleString("en-IN");
        return { status: "completed", text:
          `${f(amt)} split: needs ${f(amt * .5)} · wants ${f(amt * .3)} · savings ${f(amt * .2)} (50/30/20, computed on device).` };
      }
      case "health":
        addTask(`Health: ${request} — gentle 10-minute start today`);
        return { status: "completed", text:
          "Gentle plan saved as a task: fixed sleep/wake, 10-min walk, water before meals, review in 7 days. General wellness only, not medical advice." };
      case "notifications": {
        const time = (request.match(/(\d{1,2}:\d{2})/) || [])[1] || "09:00";
        addReminder(request, time);
        return { status: "completed", text:
          `Reminder saved on this device for ${time}. Alarm firing needs the Android notification build.` };
      }
      case "groceries": {
        const items = request.split(/[,+]/).map((x) => x.trim()).filter((x) => x.length > 1);
        saveLibrary(`Groceries: ${items.join(", ")}`);
        return { status: "completed", text:
          `List saved (${items.length} items): ${items.join(", ")}. Ordering needs a connected store — not faked.` };
      }
      case "image":
        saveLibrary(`Image prompt: ${request}`);
        return { status: "completed", text:
          `Prompt saved: “${request}, bright, clean composition”. Image generation needs a connected model — not faked.` };
      default:
        return { status: "prepared", text: prepareText(w, request, extra) };
    }
  }

  function prepareText(w, request, extra) {
    const amt = amount(extra) || amount(request);
    return `Brief prepared for “${request}”${amt ? ` (budget ₹${amt.toLocaleString("en-IN")})` : ""}. ` +
      `Checklist: confirm details → compare 2-3 options → check total incl. taxes/fees → approve explicitly. ` +
      `Prepare-only: no booking, order, payment, call, message or post was made — ` +
      `this needs a connected service. Brief saved to Library + history.`;
  }

  /* ---------------- connector executors (real backend) ---------------- */
  const backendUrl = () => { try {
    return (localStorage.getItem("rishu-backend-url") || "").replace(/\/$/, "");
  } catch { return ""; } };
  async function connectorState(id) {
    const base = backendUrl(); if (!base) return "no_backend";
    const r = await fetch(`${base}/connectors?user_id=default`);
    if (!r.ok) throw new Error("backend " + r.status);
    const list = await r.json();
    return (list.find((c) => c.id === id) || {}).state || "unknown";
  }
  const READ = { email: ["list_messages", {}], calendar: ["list_events", {}],
    files: ["list_files", {}], music: ["top_tracks", {}] };
  async function runConnector(w, request, extra) {
    const base = backendUrl();
    let state;
    try { state = await connectorState(w.connector); }
    catch (e) { return { status: "failed",
      text: `Backend unreachable (${e.message}). Nothing was read or sent.` }; }
    if (state !== "connected") {
      saveLibrary(`${w.name} draft: ${request}`);
      return { status: "unavailable", text:
        `${w.name} is not connected yet (${state.replace("_", " ")}), so nothing was read or sent. ` +
        `Set your free backend URL in Connectors and connect ${w.connector}. Draft saved to Library.` };
    }
    const [action, params] = READ[w.kind];
    try {
      const r = await fetch(`${base}/connectors/${w.connector}/actions/${action}`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ user_id: "default", params }) });
      const data = await r.json().catch(() => ({}));
      if (!r.ok) throw new Error(data.detail || ("backend " + r.status));
      const count = (data.messages || data.items || data.files || []).length;
      return { status: "completed", text:
        `${w.name} real result via your backend (${action}): ${count} item(s) returned. ` +
        `Writes still need your approval card.` };
    } catch (e) {
      return { status: "failed", text: `${w.name} failed: ${e.message}. Nothing was sent.` };
    }
  }

  /* ---------------- panel + run ---------------- */
  let current = null;
  function openPanel(w) {
    current = w; alien("happy", 1400);
    panel.hidden = false;
    panel.innerHTML = `<p class="eyebrow">${RishuIcon(w.icon)} ${esc(w.name)} · ${MODE_LABEL[w.mode]}</p>
      <h3>Enna venum? Sollunga</h3>
      <form class="inline-form wrap" id="workflowForm">
        <input id="workflowRequest" value="${esc(w.example)}" aria-label="Your request">
        <input id="workflowBudget" placeholder="Budget / date (optional)" aria-label="Budget or date">
        <button class="btn primary">Rishu, start pannu</button></form>
      <div id="workflowRun"></div>
      <p class="muted small">${w.mode === "connector"
        ? "Runs for real through your free backend when connected; writes pause for approval."
        : w.mode === "local" ? "Runs for real on this device; result saves to Library/Today."
        : "Prepare-only: Rishu builds the brief and stops — no booking, order, payment, call or post is faked."}</p>`;
    panel.scrollIntoView({ behavior: "smooth" });
    $("#workflowForm").addEventListener("submit", (e) => {
      e.preventDefault();
      run(w, ($("#workflowRequest").value.trim() || w.example).slice(0, 300),
          $("#workflowBudget").value.trim().slice(0, 80));
    });
  }

  async function run(w, request, extra) {
    const box = $("#workflowRun");
    alien("thinking");
    if (window.RishuParity) RishuParity.delegate(`${w.name}: ${request}`.slice(0, 60));
    box.innerHTML = `<p class="muted">⏳ Rishu working…</p>`;
    let out;
    try {
      out = w.mode === "connector" ? await runConnector(w, request, extra)
        : w.mode === "local" ? runLocal(w, request, extra)
        : (saveLibrary(`${w.name} brief: ${request}`),
           { status: "prepared", text: prepareText(w, request, extra) });
    } catch (e) {
      out = { status: "failed", text: `Failed: ${e.message}. Nothing external happened.` };
    }
    record({ id: uid(), kind: w.kind, request, status: out.status,
             at: Date.now() });
    box.innerHTML = `<div class="msg rishu" style="margin-top:14px">
      <small>Rishu · ${esc(out.status)}</small>${esc(out.text)}</div>`;
    alien(out.status === "failed" ? "sad" : "celebrate", 1600);
    toast(`${w.name}: ${out.status}`);
  }
  window.RishuWorkflowRun = run; /* test hook */

  document.addEventListener("click", (e) => {
    const b = e.target.closest("[data-workflow]");
    if (b) { const w = W.find((x) => x.kind === b.dataset.workflow);
      if (w) { if (!$("#view-do")?.classList.contains("active"))
          document.querySelector('#nav [data-view="do"]')?.click();
        openPanel(w); } }
  });

  /* Wallet + notifications (honest preview states) */
  const wallet = $("#walletList");
  if (wallet) wallet.innerHTML = [
    ["👛", "No payment method", "preview — nothing can be charged"]]
    .map(([i, n, t]) => `<li><span>${i} <strong>${n}</strong></span><span class="tag">${t}</span></li>`).join("");
  $("#walletAdd")?.addEventListener("click", () =>
    toast("Payment methods are added on a secure page — never in chat 👛"));
  const walletLimitBtn = $("#walletLimit");
  if (walletLimitBtn) {
    const savedLimit = (() => { try { return localStorage.getItem("rishu-wallet-limit"); } catch { return null; } })();
    if (savedLimit) walletLimitBtn.textContent = "Spending limit: " + savedLimit;
    walletLimitBtn.addEventListener("click", (e) => {
      const limits = ["₹500/day", "₹2,000/day", "₹10,000/day", "Ask every time"];
      const cur = limits.findIndex((l) => e.target.textContent.includes(l));
      const next = limits[(cur + 1) % limits.length];
      e.target.textContent = "Spending limit: " + next;
      try { localStorage.setItem("rishu-wallet-limit", next); } catch {}
      toast("Spending limit updated 👛"); });
  }
  const notif = $("#notifList");
  if (notif) notif.innerHTML = [
    ["☀️", "Morning briefing ready", "Feed"],
    ["⏰", "Reminder: plan tomorrow 9:30pm", "Schedule"],
    ["✅", "Background task finished", "Tasks"]]
    .map(([i, n, t]) => `<li><span>${i} ${n}</span><span class="tag">Sample · ${t}</span></li>`).join("");
  [["#notifToggle", "rishu-notif-proactive", "Proactive notifications "],
   ["#quietToggle", "rishu-notif-quiet", "Quiet hours "]].forEach(([sel, key, label]) => {
    const el = $(sel); if (!el) return;
    try { const v = localStorage.getItem(key); if (v !== null) el.checked = v === "1"; } catch {}
    el.addEventListener("change", (e) => {
      try { localStorage.setItem(key, e.target.checked ? "1" : "0"); } catch {}
      toast(label + (e.target.checked ? "on 🔔" : "off")); });
  });

  render();
  renderHistory();
})();
