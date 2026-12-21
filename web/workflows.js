"use strict";
/* Rishu A-Z workflows — every process a premium companion can do, as honest
   local demo flows: prepare -> approval gate (external/payment) -> result.
   Nothing here fakes a real booking, order, send, call, or charge. */
(function () {
  const $ = (s, r = document) => r.querySelector(s);
  const esc = (s) => String(s).replace(/[&<>"']/g, (c) =>
    ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const toast = (m) => { const t = $("#toast"); if (!t) return; t.textContent = m;
    t.classList.add("show"); clearTimeout(t._h);
    t._h = setTimeout(() => t.classList.remove("show"), 3400); };
  const alien = (st, ms) => { if (window.Rishu3D) Rishu3D.setState(st, ms); };

  const W = [
    ["shopping","Shopping","🛍️","commerce","Compare options within budget, checkout only after approval",1,1,"Headphones under ₹3,000"],
    ["flights","Flights","✈️","travel","Search, compare times/prices, book only after approval",1,1,"Chennai → Dubai, next Friday"],
    ["hotels","Hotels & stays","🏨","travel","Compare full-stay price, book only after approval",1,1,"2 nights in Bengaluru, near MG Road"],
    ["restaurants","Restaurant booking","🍽️","food","Find a real table, reserve only after approval",1,0,"Table for 4, Saturday 8pm"],
    ["food","Food delivery","🍔","food","Build cart, review total, order only after approval",1,1,"Biryani + raita under ₹400"],
    ["groceries","Groceries","🧺","food","List from memory, pick slot, order only after approval",1,1,"Weekly essentials restock"],
    ["travel","Trip planning","🗺️","travel","Flights, stays and a day-by-day itinerary",1,1,"3-day Pondicherry trip"],
    ["documents","Documents & decks","📄","create","Outline, draft, design, save to Library",0,0,"Pitch deck for my startup"],
    ["research","Research & search","🔎","knowledge","Search, cross-check, cited summary",1,0,"Best budget phone cameras 2026"],
    ["image","Image generation","🎨","create","Prompt, generate, refine, save to Library",0,0,"Poster for my bakery"],
    ["video","Video generation","🎬","create","Script, scenes, voice, subtitles",0,0,"30s reel about my app"],
    ["audio","Voice & audio","🎙️","create","Voice notes, narration, podcast drafts",0,0,"Narrate my morning briefing"],
    ["messaging","Messaging","💬","comms","Draft in your tone, send only after approval",1,0,"Message Amma: reaching by 9"],
    ["calls","Calls","📞","comms","Talking points first, call only after approval",1,0,"Call the clinic for an appointment"],
    ["notifications","Notifications","🔔","comms","Triggers, quiet hours, preview",0,0,"Alert me on price drops"],
    ["wallet","Wallet & payments","👛","commerce","Methods, limits, approve every payment",1,1,"Review my payment methods"],
    ["browser","Browser tasks","🌐","agent","Browse and act, pause at logins/payments",1,0,"Check my application status"],
    ["email","Email","✉️","comms","Search, summarize, draft, send after approval",1,0,"Summarize today's important mail"],
    ["calendar","Calendar","📅","agent","Find a slot, draft invite, create after approval",1,0,"Meeting with mentor tomorrow"],
    ["music","Music","🎵","media","Playlists for mood, focus and workouts",1,0,"Focus playlist, Tamil + lo-fi"],
    ["social","Social posting","📸","media","Draft, design, publish only after approval",1,0,"Post today's reel at 7:30pm"],
    ["files","Files & drive","📁","knowledge","Search, summarize, organize, share after approval",1,0,"Find my resume and summarize"],
    ["health","Health & fitness","💚","life","Activity, sleep, patterns, gentle plans",0,0,"Review my sleep this week"],
    ["finance","Money & budget","💰","life","Spending, budget, savings plan",0,0,"Where did money go this month?"],
    ["learning","Learning & study","📚","life","Study plan, practice, quizzes, progress",0,0,"Learn LangGraph in 14 days"],
    ["home","Smart home","🏠","life","Devices and routines, confirm every change",1,0,"Turn on living-room lights"]
  ].map(([kind, name, icon, cat, desc, external, payment, example]) =>
    ({ kind, name, icon, cat, desc, external: !!external, payment: !!payment, example }));

  window.RishuWorkflows = W;
  const CAT_COLOR = { commerce:"#e4572e", travel:"#2f7fd0", food:"#d99a2b", create:"#7c5cd6",
    knowledge:"#159a7c", comms:"#e0526e", media:"#c44fd6", life:"#1faa59", agent:"#b07d3c" };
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
        <p class="eyebrow">${RishuIcon(w.icon)} ${esc(w.cat)}${w.payment ? " · payment approval" : w.external ? " · approval first" : ""}</p>
        <h3>${esc(w.name)}</h3><p class="muted">${esc(w.desc)}</p>
        <div class="row"><button class="btn primary small" data-workflow="${w.kind}">Start</button>
        <span class="muted small">“${esc(w.example)}”</span></div></article>`).join("")
      || `<article class="card glass"><h3>No match</h3><p class="muted">Try “flights”, “deck” or “groceries”.</p></article>`;
  }
  $("#workflowSearch")?.addEventListener("input", (e) => render(e.target.value));

  let current = null;
  function openPanel(w) {
    current = w; alien("happy", 1400);
    panel.hidden = false;
    panel.innerHTML = `<p class="eyebrow">${RishuIcon(w.icon)} ${esc(w.name)}</p>
      <h3>Enna venum? Sollunga</h3>
      <form class="inline-form wrap" id="workflowForm">
        <input id="workflowRequest" value="${esc(w.example)}" aria-label="Your request">
        <input id="workflowBudget" placeholder="Budget / date (optional)" aria-label="Budget or date">
        <button class="btn primary">Rishu, start pannu</button></form>
      <div id="workflowRun"></div>
      <p class="muted small">Demo flow runs locally. ${w.external || w.payment
        ? "Rishu pauses for your approval before anything external" + (w.payment ? " or paid" : "") + "."
        : "Result saves to your Library."} Real integration connects at launch.</p>`;
    panel.scrollIntoView({ behavior: "smooth" });
    $("#workflowForm").addEventListener("submit", (e) => {
      e.preventDefault();
      run(w, $("#workflowRequest").value.trim() || w.example,
          $("#workflowBudget").value.trim());
    });
  }

  function run(w, request, extra) {
    const box = $("#workflowRun");
    const steps = ["Understand request", "Gather options & context",
      w.payment ? "Review total & wallet" : "Prepare result",
      w.external || w.payment ? "Your approval" : "Save to Library"];
    let i = 0, approved = !(w.external || w.payment);
    alien("thinking");
    if (window.RishuParity) RishuParity.delegate(`${w.name}: ${request}`.slice(0, 60));
    const draw = (done) => {
      box.innerHTML = `<ul class="list">${steps.map((s, idx) => `<li>
        <span>${idx < i || done ? "✅" : idx === i ? "⏳" : "○"} ${esc(s)}</span></li>`).join("")}</ul>
        ${done ? `<div class="msg rishu" style="margin-top:14px"><small>Rishu · result</small>
          ${esc(w.name)} demo complete for “${esc(request)}”${extra ? ` (${esc(extra)})` : ""}.
          Production connects the real ${esc(w.cat)} integration — no real booking, order,
          message or charge was made. Saved a summary to your Library.</div>` : ""}
        ${!approved && i >= steps.length - 1 && !done ? `<div class="row">
          <button class="btn primary" id="wfApprove">Approve ${w.payment ? "payment (demo)" : "action (demo)"}</button>
          <button class="btn ghost" id="wfDecline">Not now</button></div>` : ""}`;
      const ap = $("#wfApprove"), de = $("#wfDecline");
      if (ap) ap.addEventListener("click", () => { approved = true; i++; finish(); });
      if (de) de.addEventListener("click", () => {
        box.innerHTML = `<p class="muted">Seri, cancelled. Nothing happened — Rishu won't proceed without your yes.</p>`;
        alien("sad", 1600); });
    };
    const finish = () => {
      draw(true); alien("celebrate", 1600);
      try {
        const key = "rishu-parity-v1";
        const P = JSON.parse(localStorage.getItem(key) || "{}");
        P.library = P.library || [];
        P.library.unshift({ id: Math.random().toString(36).slice(2, 9),
          name: `${w.name}: ${request}`.slice(0, 70), kind: "document" });
        localStorage.setItem(key, JSON.stringify(P));
      } catch {}
      toast(`${w.name} demo complete ✅`);
    };
    draw(false);
    const tick = () => {
      if (i >= steps.length - 1) { draw(false); if (approved) { i++; finish(); } return; }
      i++; draw(false); setTimeout(tick, 950);
    };
    setTimeout(tick, 950);
  }

  document.addEventListener("click", (e) => {
    const b = e.target.closest("[data-workflow]");
    if (b) { const w = W.find((x) => x.kind === b.dataset.workflow);
      if (w) { if (!$("#view-do")?.classList.contains("active"))
          document.querySelector('#nav [data-view="do"]')?.click();
        openPanel(w); } }
  });

  /* Wallet + notifications (demo states) */
  const wallet = $("#walletList");
  if (wallet) wallet.innerHTML = [
    ["💳", "Card •••• 4242", "demo method"],
    ["📱", "UPI ••••@okbank", "demo method"],
    ["👛", "Rishu balance", "₹0 · demo"]]
    .map(([i, n, t]) => `<li><span>${i} <strong>${n}</strong></span><span class="tag">${t}</span></li>`).join("");
  $("#walletAdd")?.addEventListener("click", () =>
    toast("Payment methods are added on a secure page — never in chat 👛"));
  $("#walletLimit")?.addEventListener("click", (e) => {
    const limits = ["₹500/day", "₹2,000/day", "₹10,000/day", "Ask every time"];
    const cur = limits.findIndex((l) => e.target.textContent.includes(l));
    e.target.textContent = "Spending limit: " + limits[(cur + 1) % limits.length];
    toast("Spending limit updated 👛"); });
  const notif = $("#notifList");
  if (notif) notif.innerHTML = [
    ["☀️", "Morning briefing ready", "Feed"],
    ["⏰", "Reminder: plan tomorrow 9:30pm", "Schedule"],
    ["✅", "Background task finished", "Tasks"]]
    .map(([i, n, t]) => `<li><span>${i} ${n}</span><span class="tag">${t}</span></li>`).join("");
  $("#notifToggle")?.addEventListener("change", (e) =>
    toast("Proactive notifications " + (e.target.checked ? "on 🔔" : "off")));
  $("#quietToggle")?.addEventListener("change", (e) =>
    toast("Quiet hours " + (e.target.checked ? "10pm–7am 🌙" : "off")));

  render();
})();
