"use strict";
/* Rishu parity layer — feed, connectors, vault/approvals, library, spaces,
   ideas, people, background tasks, check-ins, personality, voice notes,
   reactions, options and delegation cards. Original demo implementation;
   Gmail/Calendar/Drive/GitHub/Spotify connect for real via the owner's
   free backend (OAuth); other connectors remain honest previews. */
(function () {
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const uid = () => Math.random().toString(36).slice(2, 9);
  const KEY = "rishu-parity-v1";
  const seed = () => ({
    feedPrompt: "AI jobs, money skills, health, one useful idea a day",
    feed: [], connectors: {}, vault: [],
    approvals: [{ id: uid(), action: "Send follow-up email", detail: "Demo draft to a recruiter — nothing sends without your yes", risk: "medium", decided: null }],
    library: [
      { id: uid(), name: "Resume checklist.pdf", kind: "document", sample: true },
      { id: uid(), name: "Morning briefing — today", kind: "audio", sample: true },
      { id: uid(), name: "Rishu character sheet.png", kind: "image", sample: true }],
    spaces: [
      ["Habit Tracker", "🌱", "Daily streaks Rishu nudges you about"],
      ["Budget Buddy", "💰", "Spending snapshot and savings goal"],
      ["Study Planner", "📚", "Sessions, revision and focus timer"],
      ["Workout Log", "🏋️", "Sets, streaks and recovery notes"],
      ["Job Hunt Board", "🎯", "Applications, interviews and follow-ups"],
      ["Content Studio", "🎬", "Ideas, scripts and posting calendar"]]
      .map(([name, icon, desc]) => ({ id: uid(), name, icon, desc, count: 0, sample: true })),
    ideas: [
      ["Morning voice briefing", "Rishu reads your day in 60 seconds", "Productivity"],
      ["Interview mock with Rishu", "Voice practice with instant feedback", "Career"],
      ["Auto follow-up drafts", "Approval-first drafts for pending threads", "Career"],
      ["Weekly money review", "Spending, savings and one small win", "Finance"],
      ["Sleep wind-down routine", "Gentle reminders Rishu adapts nightly", "Health"],
      ["Call Amma Sundays", "A nudge plus talking points", "Relationships"]]
      .map(([title, detail, cat]) => ({ id: uid(), title, detail, cat, acted: false, sample: true })),
    people: [{ id: uid(), name: "Amma", relation: "family", note: "Sample: call on Sundays", sample: true }],
    bgTasks: [], personality: { emoji: 2, pro: 2, speed: 1, checkin: true },
    accessories: {}, reactions: {}, mood: null
  });
  let P;
  const R = window.RishuResilience;
  try {
    const raw = R ? R.readJSON(KEY, null) : JSON.parse(localStorage.getItem(KEY));
    P = Object.assign(seed(), raw && typeof raw === "object" && !Array.isArray(raw) ? raw : {});
  } catch { P = seed(); }
  /* Shape guard: corrupt collections reset to seed instead of crashing renders. */
  const seedShape = seed();
  for (const k of ["feed", "vault", "approvals", "library", "spaces", "ideas", "people", "bgTasks"])
    if (!Array.isArray(P[k])) P[k] = seedShape[k];
  for (const k of ["connectors", "personality", "accessories", "reactions"])
    if (!P[k] || typeof P[k] !== "object" || Array.isArray(P[k])) P[k] = seedShape[k];
  /* Entry-level guard: one malformed row must never crash every render. */
  const objArr = (k) => { P[k] = P[k].filter((x) => x && typeof x === "object" && !Array.isArray(x)); };
  ["feed", "vault", "approvals", "library", "spaces", "ideas", "people", "bgTasks"].forEach(objArr);
  P.personality = Object.assign({ emoji: 2, pro: 2, speed: 1, checkin: true }, P.personality);
  P.personality.speed = Math.max(0.5, Math.min(2, Number(P.personality.speed) || 1));
  P.personality.emoji = Math.max(0, Math.min(3, Number(P.personality.emoji) || 0));
  P.personality.pro = Math.max(0, Math.min(3, Number(P.personality.pro) || 0));
  if (typeof P.feedPrompt !== "string" || !P.feedPrompt) P.feedPrompt = seedShape.feedPrompt;
  P.spaces.forEach((x) => { x.name = String(x.name || "Space"); x.desc = String(x.desc || "");
    x.count = Math.max(0, Number(x.count) || 0); x.id = String(x.id || uid()); });
  P.library.forEach((x) => { x.name = String(x.name || "Item"); x.id = String(x.id || uid()); });
  P.ideas.forEach((x) => { x.title = String(x.title || "Idea"); x.detail = String(x.detail || ""); x.id = String(x.id || uid()); });
  P.people.forEach((x) => { x.name = String(x.name || "Person"); x.id = String(x.id || uid()); });
  P.bgTasks = P.bgTasks.filter((x) => Array.isArray(x.steps) && x.steps.length).slice(0, 20);
  const save = () => { if (R) R.writeJSON(KEY, P);
    else try { localStorage.setItem(KEY, JSON.stringify(P)); } catch {} };
  const toast = (m) => { const t = $("#toast"); if (!t) return; t.textContent = m; t.classList.add("show");
    clearTimeout(t._h); t._h = setTimeout(() => t.classList.remove("show"), 3200); };
  const alien = (state, ms) => { if (window.Rishu3D) Rishu3D.setState(state, ms); };
  const celebrate = () => { if (window.Rishu3D) Rishu3D.celebrate(); if (navigator.vibrate) navigator.vibrate(12); };
  const goChat = (prompt) => {
    document.querySelector('[data-view="chat"]')?.click();
    const input = $("#chatInput");
    if (input && prompt) { input.value = prompt; $("#composer")?.requestSubmit(); }
  };

  /* ---------------- Feed + briefings + check-in ---------------- */
  function genFeed() {
    const main = (R ? R.readJSON("rishu-demo-v1", {}) : {}) || {};
    const arr = (v) => (Array.isArray(v) ? v : []);
    const open = arr(main.tasks).filter((t) => t && !t.done).length;
    const goals = arr(main.goals);
    P.feed = [
      { id: uid(), kind: "☀️ Briefing", title: "Your day at a glance",
        body: `${open} open task(s), ${goals.length} goal(s) in motion. Focus: ${P.feedPrompt}.` },
      { id: uid(), kind: "🎯 Insight", title: "Goal momentum",
        body: goals[0] ? `“${String(goals[0].title || "Goal").replace(/^Sample:\s*/, "")}” is ${Math.max(0, Math.min(100, Number(goals[0].progress) || 0))}% there — one 25-minute block today.` : "Add a goal and Rishu will track momentum here." },
      { id: uid(), kind: "💡 Idea", title: "One useful idea",
        body: "Turn one repeated task into a template Rishu runs for you every time." },
      { id: uid(), kind: "🧠 Memory", title: "Working for you",
        body: `${arr(main.memories).length} memories, ${arr(main.reminders).length} reminders — all on this device.` }];
    save(); renderFeed();
  }
  function renderFeed() {
    const g = $("#feedGrid"); if (!g) return;
    if (!P.feed.length && !P.feedCleared) genFeed();
    if (!P.feed.length) { g.innerHTML = `<article class="card glass"><h3>Feed cleared</h3><p class="muted">Update your feed instructions above to generate a fresh feed.</p></article>`; const fp0=$("#feedPrompt"); if(fp0&&!fp0.value)fp0.value=P.feedPrompt; return; }
    g.innerHTML = P.feed.map((u) => `<article class="card glass feed-card">
      <p class="eyebrow">${esc(u.kind)}</p><h3>${esc(u.title)}</h3><p class="muted">${esc(u.body)}</p>
      <div class="row feed-actions"><button class="btn ghost small" data-feed-like="${esc(u.id)}" aria-pressed="${!!u.liked}">${u.liked ? "♥ Liked" : "♡ Like"}</button>
      <button class="btn ghost small" data-feed-ask="${esc(u.title)}">Discuss</button>
      <button class="btn primary small" data-feed-do="${esc(u.title)}">Let's do it</button>
      <span class="muted small feed-time">${esc(u.time || "Today")}</span>
      <button class="icon-btn" data-feed-dismiss="${esc(u.id)}" aria-label="Dismiss">✕</button></div></article>`).join("");
    const fp = $("#feedPrompt"); if (fp && !fp.value) fp.value = P.feedPrompt;
  }
  $("#feedPromptForm")?.addEventListener("submit", (e) => { e.preventDefault();
    P.feedPrompt = $("#feedPrompt").value.trim() || P.feedPrompt; P.feedCleared=false;
    const it=$("#feedInstructionText"); if(it)it.textContent=P.feedPrompt;
    genFeed(); toast("Feed updated 📰"); });
  $("#briefingBtn")?.addEventListener("click", () => goChat("Plan my day"));
  $("#checkinBtn")?.addEventListener("click", () => {
    document.querySelector('[data-view="today"]')?.click(); alien("happy", 1800); toast("Epdi irukkeenga? Mood select pannunga 💚"); });

  /* ---------------- Connectors + vault + approvals ---------------- */
  const CONNECTORS = [
    ["zomato","Zomato","utensils","#e23744","Featured","Order food · approve before paying"],
    ["swiggy","Swiggy","basket","#fc8019","Featured","Food & groceries · approve before paying"],
    ["calendar","Calendar","calendar","#2f7fd0","Featured","Read events · create with approval"],
    ["gmail","Gmail","mail","#d64541","Featured","Read mail · draft · send with approval"],
    ["spotify","Spotify","music","#1db954","Featured","Library · playlists · playback"],
    ["drive","Drive","folder","#d99a2b","Productivity","Search files · share with approval"],
    ["sheets","Sheets","grid","#1faa59","Productivity","Read & update spreadsheets"],
    ["docs","Docs","doc","#2f7fd0","Productivity","Read & draft documents"],
    ["outlook","Outlook","mail","#2564cf","Productivity","Mail & calendar · send with approval"],
    ["canva","Canva","image","#7c5cd6","Productivity","Designs & exports"],
    ["dropbox","Dropbox","cloud","#2564cf","Productivity","Files & sharing with approval"],
    ["zoom","Zoom","video","#2d8cff","Productivity","Meetings · join with approval"],
    ["github","GitHub","gear","#8b7bb8","Productivity","Read repos · write with approval"],
    ["instagram","Instagram","camera","#e0526e","Social","Read profile · post with approval"],
    ["facebook","Facebook","chat","#2f6fd0","Social","Posts, groups, Pages & Marketplace"],
    ["messenger","Messenger","chat","#7c5cd6","Social","Read chats · send with approval"],
    ["threads","Threads","chat","#9a9aa5","Social","Read feed · post with approval"],
    ["instagram-messages","Instagram Messages","chat","#c44fd6","Social","Read DMs · reply with approval"],
    ["meta-business","Meta Business","bag","#2f6fd0","Business","Pages, ads & insights"],
    ["eight-sleep","Eight Sleep","moon","#5b7fd6","Health","Sleep score & temperature"],
    ["withings","Withings","heart","#159a7c","Health","Weight, sleep & activity"],
    ["health-connect","Health Connect","heart","#159a7c","Health","Activity, sleep & workouts (Android)"],
    ["radisson","Radisson","bed","#b07d3c","Travel","Hotels · book with approval"],
    ["turkish","Turkish Airlines","plane","#d63a2e","Travel","Flights · book with approval"],
    ["car-rental","Car Rental","car","#2f7fd0","Travel","Cars · book with approval"],
    ["travelclub","TravelClub","map","#159a7c","Travel","Trips & stays"],
    ["staythere","StayThere","bed","#e0526e","Travel","Stays · book with approval"],
    ["opentable","OpenTable","utensils","#d63a52","Food","Find tables · reserve with approval"],
    ["deglaze","Deglaze","utensils","#d99a2b","Food","Recipes & cooking"],
    ["uber-parcel","Uber Parcel","pin","#9a9aa5","Errands","Courier · book with approval"],
    ["contacts","Contacts","phone","#2f7fd0","From this device","Find people you know"],
    ["messages","Messages","chat","#1faa59","From this device","Read & draft texts"],
    ["dialer","Phone dialer","phone","#159a7c","From this device","Call with approval"],
    ["notifications","Notifications","bell","#d99a2b","From this device","Alerts that matter"],
    ["call-log","Call Log","phone","#7c5cd6","From this device","Recent calls & follow-ups"],
    ["rishu-mail","Rishu Mail","mail","#e4572e","From this device","Forward mail to Rishu"]]
    .map(([id,name,icon,color,cat,scopes])=>({id,name,icon,color,cat,scopes}));
  window.RishuConnectors = CONNECTORS;
  const REAL_CONNECTORS = ["gmail", "calendar", "drive", "github", "spotify"];
  let backendUrl = ""; try { backendUrl = localStorage.getItem("rishu-backend-url") || ""; } catch {}
  let backendStates = {}; /* id -> connected|ready_to_connect|setup_needed */
  async function refreshBackend() {
    const pill = $("#backendStatus"), input = $("#backendUrl");
    if (input && document.activeElement !== input) input.value = backendUrl;
    if (!backendUrl) { backendStates = {}; if (pill) pill.textContent = "No backend set — previews only"; renderConnectors(); return; }
    try {
      const r = await fetch(backendUrl.replace(/\/$/, "") + "/connectors?user_id=default");
      if (!r.ok) throw new Error("bad status");
      const list = await r.json();
      backendStates = {}; list.forEach((c) => { backendStates[c.id] = c.state; });
      const on = list.filter((c) => c.state === "connected").length;
      if (pill) pill.textContent = `Backend connected · ${on}/5 accounts linked`;
    } catch { backendStates = {}; if (pill) pill.textContent = "Backend unreachable — previews only"; }
    renderConnectors();
  }
  document.addEventListener("click", async (e) => {
    if (e.target.closest("#backendSave")) {
      backendUrl = ($("#backendUrl")?.value || "").trim().replace(/\/$/, "");
      if (backendUrl && !/^https:\/\//i.test(backendUrl) &&
          !/^http:\/\/(localhost|127\.0\.0\.1)(:\d+)?$/i.test(backendUrl)) {
        toast("Backend URL HTTPS dhaan venum (localhost thavira) — save pannala");
        return;
      }
      try { localStorage.setItem("rishu-backend-url", backendUrl); } catch {}
      toast(backendUrl ? "Backend URL saved, checking…" : "Backend URL cleared");
      refreshBackend(); return;
    }
    const dc = e.target.closest("[data-connector-disconnect]");
    if (dc && backendUrl) {
      await fetch(`${backendUrl}/connectors/${dc.dataset.connectorDisconnect}?user_id=default`, { method: "DELETE" }).catch(() => {});
      toast("Disconnected — token deleted from backend"); refreshBackend();
    }
  });
  let connectorQuery = "", pendingConnector = null, connectorTab = "available";
  function renderConnectors() {
    const g = $("#connectorGrid"); if (!g) return;
    const q = connectorQuery.toLowerCase();
    const shown = CONNECTORS.filter((c) =>
      (connectorTab === "available" || P.connectors[c.id]) &&
      (!q || (c.name + " " + c.cat + " " + c.scopes).toLowerCase().includes(q)));
    const onCount = CONNECTORS.filter((c) => P.connectors[c.id]).length;
    const count = $("#connectorCount");
    if (count) count.textContent = `${onCount} previewed · ${CONNECTORS.length} previews (demo)`;
    let lastCat = ""; g.innerHTML = shown.length ? shown.map((c) => {
      const head = c.cat !== lastCat ? `<h4 class="conn-cat-head">${esc(lastCat = c.cat)}</h4>` : "";
      const on = !!P.connectors[c.id];
      const real = REAL_CONNECTORS.includes(c.id), st = backendStates[c.id];
      const pill = real
        ? (st === "connected" ? '<span class="status-dot-sm"></span> Connected'
           : st === "ready_to_connect" ? "Ready to connect" : "Setup needed")
        : (on ? '<span class="status-dot-sm"></span> Preview only' : "Preview");
      const actionBtn = real
        ? (st === "connected"
            ? `<button class="btn ghost small" data-connector-disconnect="${esc(c.id)}">Disconnect</button>`
            : `<button class="btn primary small" data-connector="${esc(c.id)}">Connect</button>`)
        : `<button class="btn ${on ? "ghost" : "primary"} small" data-connector="${esc(c.id)}">${on ? "Hide preview" : "Preview"}</button>`;
      return head + `<article class="card glass connector-card${on || st === "connected" ? " is-on" : ""}" style="--c:${c.color}">
        <div class="connector-head">
          <span class="connector-ico" aria-hidden="true">${RishuIcon(c.icon)}</span>
          <div><p class="connector-cat">${esc(c.cat)}</p><h3>${esc(c.name)}</h3></div>
          <span class="pill${on || st === "connected" ? " on" : ""}" style="margin-left:auto">${pill}</span>
        </div>
        <p class="muted">${esc(c.scopes)}</p>
        <div class="row"><button class="btn ghost small" data-connector-view="${esc(c.id)}">View</button>
        ${actionBtn}
        ${on ? `<button class="btn ghost small" data-connector-use="${esc(c.name)}">Ask Rishu (demo)</button>` : ""}</div></article>`;
    }).join("")
    : `<article class="card glass"><h3>🌱 No connector matches</h3><p class="muted">Try “mail”, “music”, “health” or “flights” — all ${CONNECTORS.length} connectors are listed here.</p></article>`;
    const v = $("#vaultList");
    if (v) v.innerHTML = P.vault.length ? P.vault.map((e) =>
      `<li><span>🔐 <strong>${esc(e.service)}</strong> · ${esc(e.label)}</span><span class="tag">preview label</span></li>`).join("")
      : `<li><span class="muted">No logins saved yet.</span></li>`;
    const a = $("#approvalList");
    if (a) { const pending = P.approvals.filter((x) => x.decided === null);
      a.innerHTML = pending.length ? pending.map((x) => `<li class="approval-item"><span>
        <strong>${esc(x.action)}</strong><br><small class="muted">${esc(x.detail)} · risk: ${esc(x.risk)}</small></span>
        <button class="btn primary small" data-approve-card="${esc(x.id)}">Approve</button>
        <button class="btn ghost small" data-decline-card="${esc(x.id)}">Decline</button></li>`).join("")
        : `<li><span class="muted">Nothing waiting. Rishu asks before every external action.</span></li>`; }
  }
  $("#connectorSearch")?.addEventListener("input", (e) => {
    connectorQuery = e.target.value; renderConnectors(); });
  document.addEventListener("click", (e) => {
    const t = e.target.closest("[data-conn-tab]");
    if (t) { connectorTab = t.dataset.connTab;
      document.querySelectorAll("[data-conn-tab]").forEach((b) =>
        b.setAttribute("aria-selected", String(b === t)));
      renderConnectors(); }
    const v = e.target.closest("[data-connector-view]");
    if (v) { const c = CONNECTORS.find((x) => x.id === v.dataset.connectorView);
      if (c) openConnectorModal(c); }
  });
  /* Connect demo flow: permission sheet -> confirm -> connected state */
  function openConnectorModal(c) {
    pendingConnector = c;
    const m = $("#connectorModal"); if (!m) return;
    $("#connectorModalIcon").innerHTML = RishuIcon(c.icon);
    $("#connectorModalIcon").style.setProperty("--c", c.color);
    const real = REAL_CONNECTORS.includes(c.id), st = backendStates[c.id];
    $("#connectorModalTitle").textContent = real ? `Connect ${c.name}` : `${c.name} preview (not connected)`;
    $("#connectorModalText").textContent = real
      ? (st === "ready_to_connect"
          ? `Real OAuth: you will sign in on ${c.name}'s own secure page. Rishu never sees your password, tokens stay encrypted on your backend, and writes still need your approval.`
          : `Backend setup needed first: set your free backend URL above and create the free ${c.name} OAuth app (see docs/CONNECTORS.md). Until then this cannot sign you in.`)
      : `Preview only: Rishu cannot access ${c.name} in this version and this does not sign you in. A future live connection would be opt-in and approval-gated.`;
    $("#connectorModalConfirm").textContent = real ? "Continue to sign-in" : "Preview";
    $("#connectorModalScopes").innerHTML = c.scopes.split("·").map((sc) =>
      `<li>${esc(sc.trim())}</li>`).join("") +
      (real ? `<li>Read scopes first · writes approval-gated</li>` : `<li>No account is accessed in this version</li>`);
    m.hidden = false; $("#connectorModalConfirm").focus();
  }
  function closeConnectorModal() { const m = $("#connectorModal"); if (m) m.hidden = true; pendingConnector = null; }
  $("#connectorModalCancel")?.addEventListener("click", closeConnectorModal);
  $("#connectorModal")?.addEventListener("click", (e) => { if (e.target.id === "connectorModal") closeConnectorModal(); });
  document.addEventListener("keydown", (e) => { if (e.key === "Escape") closeConnectorModal(); });
  $("#connectorModalConfirm")?.addEventListener("click", async () => {
    if (!pendingConnector) return;
    const c = pendingConnector;
    if (REAL_CONNECTORS.includes(c.id)) {
      if (!backendUrl) { toast("Set your free backend URL first — see docs/CONNECTORS.md"); closeConnectorModal(); return; }
      try {
        const r = await fetch(`${backendUrl}/connectors/${c.id}/begin`, {
          method: "POST", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ user_id: "default" }) });
        const data = await r.json();
        if (!r.ok || !data.auth_url || !/^https:\/\//i.test(data.auth_url))
          throw new Error(data.detail || "begin failed");
        location.href = data.auth_url; return;
      } catch (err) { toast(`Cannot connect yet: ${err.message}`); closeConnectorModal(); return; }
    }
    P.connectors[c.id] = true; save(); renderConnectors();
    celebrate(); toast(`${c.name} preview only — not connected, no sign-in happened`);
    closeConnectorModal(); });
  refreshBackend();
  $("#vaultForm")?.addEventListener("submit", (e) => { e.preventDefault();
    const v = $("#vaultService").value.trim(); if (!v) return;
    P.vault.push({ id: uid(), service: v, label: "Preview label only — no password stored" });
    $("#vaultService").value = ""; save(); renderConnectors();
    toast("Preview label saved — no password stored"); });

  /* ---------------- Library / spaces / ideas / people ---------------- */
  const KIND_ICON = { document: "📄", audio: "🎙️", image: "🖼️", file: "📁", note: "📝", space: "✨" };
  function renderLibrary() {
    const l = $("#libraryList"); if (!l) return;
    l.innerHTML = P.library.length ? P.library.map((i) => `<li>
      <span>${KIND_ICON[i.kind] || "📁"} ${esc(i.name)}</span>${i.sample ? '<span class="tag">Sample</span>' : ""}
      <button class="icon-btn" data-lib-del="${esc(i.id)}" aria-label="Remove">✕</button></li>`).join("")
      : `<li><span class="muted">Nothing here yet — attach a file in chat.</span></li>`;
    const mg = $("#mediaGrid");
    if (mg) mg.innerHTML = P.library.filter((i) => ["image", "audio", "video"].includes(i.kind))
      .concat([{ name: "Rishu character", kind: "image" }, { name: "Morning briefing", kind: "audio" }])
      .map((i) => `<figure class="media-tile"><img src="${window.RISHU_IMG||"character.svg"}" alt="">
        <figcaption>${esc(i.name)}<small>${esc(i.kind)}</small></figcaption></figure>`).join("");
  }
  $("#libraryForm")?.addEventListener("submit", (e) => { e.preventDefault();
    const v = $("#libraryInput").value.trim(); if (!v) return;
    P.library.unshift({ id: uid(), name: v, kind: "note" }); $("#libraryInput").value = "";
    save(); renderLibrary(); toast("Saved to Library 📚"); });

  function renderSpaces() {
    const g = $("#spacesGrid"); if (!g) return;
    g.innerHTML = P.spaces.map((s) => `<article class="card glass space-card">
      <h3>${esc(s.name)}</h3><p class="muted">${esc(s.desc)}</p>
      <p class="muted small">${s.count} entr${s.count === 1 ? "y" : "ies"}${s.sample ? " · sample space" : ""}</p>
      <div class="row"><button class="btn primary small" data-space-open="${esc(s.id)}">Open</button>
      <button class="btn ghost small" data-space-add="${esc(s.id)}">+ Log entry</button></div></article>`).join("");
  }
  $("#spaceForm")?.addEventListener("submit", (e) => { e.preventDefault();
    const v = $("#spaceInput").value.trim(); if (!v) return;
    P.spaces.unshift({ id: uid(), name: v, icon: "✨", desc: "Custom space drafted by Rishu (demo)", count: 0 });
    $("#spaceInput").value = ""; save(); renderSpaces(); celebrate(); toast("Space created ✨"); });

  function renderIdeas() {
    const g = $("#ideasGrid"); if (!g) return;
    let lastIdeaCat = "";
    g.innerHTML = [...P.ideas].sort((a, b) => (a.cat || "Yours").localeCompare(b.cat || "Yours")).map((i) => {
      const cat = i.cat || "Yours";
      const head = cat !== lastIdeaCat ? `<h4 class="conn-cat-head">${esc(lastIdeaCat = cat)}</h4>` : "";
      return head + `<article class="card glass">
      <p class="eyebrow">${esc(cat)}${i.acted ? " · tried ✓" : ""}</p><h3>${esc(i.title)}</h3>
      <p class="muted">${esc(i.detail)}</p>
      <div class="row"><button class="btn primary small" data-idea-try="${esc(i.id)}">Try it</button>
      <button class="icon-btn" data-idea-del="${esc(i.id)}" aria-label="Dismiss idea">✕</button></div></article>`; }).join("");
  }
  $("#ideaForm")?.addEventListener("submit", (e) => { e.preventDefault();
    const v = $("#ideaInput").value.trim(); if (!v) return;
    P.ideas.unshift({ id: uid(), title: v, detail: "Your idea — Rishu will shape it with you", acted: false });
    $("#ideaInput").value = ""; save(); renderIdeas(); toast("Idea saved 💡"); });

  function renderPeople() {
    const l = $("#peopleList"); if (!l) return;
    l.innerHTML = P.people.length ? P.people.map((p) => `<li>
      <span>👤 <strong>${esc(p.name)}</strong>${p.relation ? ` · ${esc(p.relation)}` : ""}
      ${p.note ? `<br><small class="muted">${esc(p.note)}</small>` : ""}</span>
      ${p.sample ? '<span class="tag">Sample</span>' : ""}
      <button class="icon-btn" data-person-del="${esc(p.id)}" aria-label="Forget person">✕</button></li>`).join("")
      : `<li><span class="muted">No people remembered yet.</span></li>`;
  }
  $("#personForm")?.addEventListener("submit", (e) => { e.preventDefault();
    const name = $("#personName").value.trim(); if (!name) return;
    P.people.unshift({ id: uid(), name, relation: $("#personRelation").value.trim(),
      note: $("#personNote").value.trim() });
    e.target.reset(); save(); renderPeople(); alien("happy", 1600); toast("Remembered 👤"); });

  /* ---------------- Background tasks / delegation ---------------- */
  function renderBgTasks() {
    const l = $("#bgTaskList"); if (!l) return;
    l.innerHTML = P.bgTasks.length ? P.bgTasks.slice(0, 5).map((t) => `<li>
      <span>${t.phase === "done" ? "✅" : "⏳"} <strong>${esc(t.title)}</strong>
      <br><small class="muted">${esc(t.steps[Math.min(t.step, t.steps.length - 1)])} · ${t.phase}</small>
      <span class="progress slim"><span style="width:${Math.round(t.step / t.steps.length * 100)}%"></span></span></span></li>`).join("")
      : `<li><span class="muted">No background tasks. Delegate one — Rishu works while you live.</span></li>`;
  }
  function delegate(title) {
    let plan = "free";
    try { const ent = JSON.parse(localStorage.getItem("rishu-entitlement") || "null");
      if (ent && Date.now() < Date.parse(ent.expiry_time) &&
          (ent.plan === "plus" || ent.plan === "pro")) plan = ent.plan; } catch {}
    const cap = plan === "pro" ? Infinity : plan === "plus" ? 25 : 1;
    if (P.bgTasks.filter((t) => t.phase === "running").length >= cap) {
      toast(plan === "free"
        ? "Free-la oru proactive task dhaan — mudinja apram delegate pannunga, illa Plus upgrade"
        : "Proactive task limit mudinjiduchu");
      return null;
    }
    const task = { id: uid(), title: String(title).slice(0, 80), phase: "running", step: 0,
      steps: ["Understand request", "Gather context", "Prepare result", "Verify before reporting"] };
    P.bgTasks.unshift(task); P.bgTasks = P.bgTasks.slice(0, 20);
    save(); renderBgTasks(); alien("thinking");
    const tick = () => { task.step++;
      if (task.step >= task.steps.length) { task.phase = "done"; save(); renderBgTasks();
        celebrate(); toast(`Done: ${title} ✅ (demo — no external action)`); return; }
      save(); renderBgTasks(); setTimeout(tick, 1400); };
    setTimeout(tick, 1400);
    return task;
  }
  $("#delegateBtn")?.addEventListener("click", () =>
    delegate("Prepare today's follow-ups"));
  window.RishuParity = { delegate, state: P, save, genFeed, renderFeed, renderLibrary, renderSpaces, renderIdeas };

  /* ---------------- Mood check-in ---------------- */
  const MOOD_REPLY = { great: ["Super! Andha energy-oda innaiku oru periya win edukalaam 🔥", "celebrate"],
    okay: ["Seri, steady-aa polaam. Oru chinna next step podhum 🙂", "happy"],
    tired: ["Rest mukkiyam. Light-aa plan panni, seekiram mudikkalaam 💚", "sad"],
    stressed: ["Deep breath. Ellathayum chinna steps-aa pirichu naan help panren 🫂", "sad"] };
  document.addEventListener("click", (e) => {
    const m = e.target.closest("[data-mood]");
    if (m) { P.mood = m.dataset.mood; save();
      const [note, mood] = MOOD_REPLY[m.dataset.mood];
      const el = $("#moodNote"); if (el) el.textContent = note;
      alien(mood, 2200); toast("Check-in saved 💚"); }
  });

  /* ---------------- Personality + accessories ---------------- */
  function renderPersonality() {
    const p = P.personality;
    const set = (id, v) => { const el = $(id); if (el) el.value = v; };
    set("#emojiRange", p.emoji); set("#proRange", p.pro); set("#speedRange", p.speed);
    const ct = $("#checkinToggle"); if (ct) ct.checked = !!p.checkin;
    const label = (id, v) => { const el = $(id); if (el) el.textContent = `(${v})`; };
    label("#emojiVal", ["none", "light", "friendly", "expressive"][p.emoji]);
    label("#proVal", ["quiet", "gentle", "proactive", "full partner"][p.pro]);
    label("#speedVal", p.speed.toFixed(1) + "×");
    $$("[data-accessory]").forEach((b) =>
      b.setAttribute("aria-pressed", String(!!P.accessories[b.dataset.accessory])));
    if (window.Rishu3D && Rishu3D.setAccessory)
      Object.entries(P.accessories).forEach(([k, v]) => Rishu3D.setAccessory(k, v));
  }
  [["#emojiRange", "emoji", Number], ["#proRange", "pro", Number], ["#speedRange", "speed", Number]]
    .forEach(([id, key, cast]) => $(id)?.addEventListener("input", (e) => {
      P.personality[key] = cast(e.target.value); save(); renderPersonality(); }));
  $("#checkinToggle")?.addEventListener("change", (e) => {
    P.personality.checkin = e.target.checked; save(); toast("Daily check-in " + (e.target.checked ? "on 💚" : "off")); });

  /* ---------------- Global parity clicks ---------------- */
  document.addEventListener("click", (e) => {
    const on = (sel) => e.target.closest(sel);
    let b;
    if ((b = on("[data-feed-like]"))) { const u = P.feed.find((x) => x.id === b.dataset.feedLike);
      if (u) { u.liked = !u.liked; save(); renderFeed(); } }
    else if ((b = on("[data-feed-do]"))) goChat("Let's do it: " + b.dataset.feedDo);
    else if ((b = on("[data-feed-dismiss]"))) { P.feed = P.feed.filter((x) => x.id !== b.dataset.feedDismiss); if(!P.feed.length)P.feedCleared=true; save(); renderFeed(); }
    else if ((b = on("[data-feed-ask]"))) goChat("Tell me more: " + b.dataset.feedAsk);
    else if ((b = on("[data-connector]"))) { const id = b.dataset.connector;
      if (P.connectors[id] && !REAL_CONNECTORS.includes(id)) { P.connectors[id] = false; save(); renderConnectors(); toast("Preview hidden"); }
      else { const c = CONNECTORS.find((x) => x.id === id); if (c) openConnectorModal(c); } }
    else if ((b = on("[data-connector-use]"))) goChat(`Use ${b.dataset.connectorUse} to help me today`);
    else if ((b = on("[data-approve-card]")) || (b = on("[data-decline-card]"))) {
      const id = b.dataset.approveCard || b.dataset.declineCard;
      const card = P.approvals.find((x) => x.id === id);
      if (card) { card.decided = !!b.dataset.approveCard; save(); renderConnectors();
        toast(card.decided ? "Approved (demo — nothing sent) ✅" : "Declined. Nothing happened.");
        if (card.decided) celebrate(); } }
    else if ((b = on("[data-lib-del]"))) { P.library = P.library.filter((x) => x.id !== b.dataset.libDel); save(); renderLibrary(); }
    else if ((b = on("[data-space-add]"))) { const s = P.spaces.find((x) => x.id === b.dataset.spaceAdd);
      if (s) { s.count++; save(); renderSpaces(); celebrate(); toast(`Logged in ${s.name} ${s.icon}`); } }
    else if ((b = on("[data-space-open]"))) { const s = P.spaces.find((x) => x.id === b.dataset.spaceOpen);
      const d = $("#spaceDetail");
      if (s && d) { d.hidden = false;
        d.innerHTML = `<p class="eyebrow">Space</p><h3>${esc(s.name)}</h3>
          <p class="muted">${esc(s.desc)}. ${s.count} entries logged. Rishu keeps this updated and nudges you in chat.</p>
          <div class="row"><button class="btn primary small" data-space-add="${esc(s.id)}">+ Log entry</button>
          <button class="btn ghost small" data-space-ask="${esc(s.name)}">Ask Rishu about it</button></div>`;
        d.scrollIntoView({ behavior: "smooth" }); alien("happy", 1600); } }
    else if ((b = on("[data-space-ask]"))) goChat("Help me with my " + b.dataset.spaceAsk);
    else if ((b = on("[data-idea-try]"))) { const i = P.ideas.find((x) => x.id === b.dataset.ideaTry);
      if (i) { i.acted = true; save(); renderIdeas(); goChat(i.title); } }
    else if ((b = on("[data-idea-del]"))) { P.ideas = P.ideas.filter((x) => x.id !== b.dataset.ideaDel); save(); renderIdeas(); }
    else if ((b = on("[data-person-del]"))) { P.people = P.people.filter((x) => x.id !== b.dataset.personDel); save(); renderPeople(); }
    else if ((b = on("[data-accessory]"))) { const name = b.dataset.accessory;
      P.accessories[name] = !P.accessories[name];
      if (name === "glasses" && P.accessories[name]) P.accessories.sunglasses = false;
      if (name === "sunglasses" && P.accessories[name]) P.accessories.glasses = false;
      save(); renderPersonality();
      if (P.accessories[name]) { alien("wave", 1500); toast("New look! 😎"); } }
  });

  /* ---------------- Chat: reactions, options, voice notes, attach, delegation ---------------- */
  const messagesEl = $("#messages");
  function decorateMessages() {
    if (!messagesEl) return;
    $$(".msg.rishu", messagesEl).forEach((msg, idx) => {
      if (msg.querySelector(".reactions")) return;
      const key = msg.dataset.mid || ("i" + idx);
      const bar = document.createElement("div");
      bar.className = "reactions";
      bar.innerHTML = ["❤️", "🔥", "👍", "😂"].map((em) =>
        `<button type="button" data-react="${em}" data-msg="${esc(key)}" aria-label="React ${em}">${em}</button>`).join("") +
        (P.reactions[key] ? `<span class="reacted">${esc(P.reactions[key])}</span>` : "");
      msg.appendChild(bar);
    });
    const last = $$(".msg.rishu", messagesEl).pop();
    if (last && !last.querySelector(".options-row") && /which|venum|edhu/i.test(last.textContent)) {
      const row = document.createElement("div");
      row.className = "options-row";
      row.innerHTML = ["Plan my day", "Remind me at 7:30 pm", "Remember: I like morning focus"]
        .map((o) => `<button type="button" data-option="${esc(o)}">${esc(o)}</button>`).join("");
      last.appendChild(row);
    }
  }
  if (messagesEl) new MutationObserver(() => decorateMessages())
    .observe(messagesEl, { childList: true });
  document.addEventListener("click", (e) => {
    const r = e.target.closest("[data-react]");
    if (r) { P.reactions[r.dataset.msg] = r.dataset.react; save();
      const span = document.createElement("span"); span.className = "reacted"; span.textContent = r.dataset.react;
      r.parentElement.querySelector(".reacted")?.remove(); r.parentElement.appendChild(span);
      alien("happy", 1500); return; }
    const o = e.target.closest("[data-option]");
    if (o) goChat(o.dataset.option);
  });

  /* Delegation cards: research/check/book-style requests run in background */
  $("#composer")?.addEventListener("submit", () => {
    const text = ($("#chatInput")?.value || "").trim();
    if (/research|investigate|check|compare|find|book|schedule a|prepare/i.test(text) && text.length > 12)
      setTimeout(() => { delegate(text.slice(0, 60));
        toast("Delegated — Rishu works in background ⏳"); }, 900);
  }, true);

  /* Voice notes: real recording when available, simulated waveform otherwise */
  let recorder = null, chunks = [], recStart = 0;
  $("#voiceNoteBtn")?.addEventListener("click", async () => {
    const btn = $("#voiceNoteBtn");
    if (recorder && recorder.state === "recording") { recorder.stop(); return; }
    alien("listening");
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      recorder = new MediaRecorder(stream); chunks = []; recStart = Date.now();
      btn.textContent = "⏹"; btn.classList.add("recording");
      btn.setAttribute("aria-label", "Stop and send voice note");
      toast("Recording voice note… tap ⏹ to send");
      recorder.ondataavailable = (ev) => chunks.push(ev.data);
      recorder.onstop = () => {
        stream.getTracks().forEach((t) => t.stop());
        btn.innerHTML = window.RishuIcon ? RishuIcon("mic") : "🎙";
        btn.classList.remove("recording"); btn.setAttribute("aria-label", "Send a voice note");
        const secs = Math.max(1, Math.round((Date.now() - recStart) / 1000));
        const url = URL.createObjectURL(new Blob(chunks, { type: recorder.mimeType || "audio/webm" }));
        addVoiceNote(url, secs);
      };
      recorder.start();
    } catch {
      btn.innerHTML = window.RishuIcon ? RishuIcon("mic") : "🎙";
      toast("Mic unavailable — demo voice note mattum (real recording illa) 🎙");
      setTimeout(() => addVoiceNote(null, 4), 900);
    }
  });
  function addVoiceNote(url, secs) {
    if (!messagesEl) return;
    const bars = Array.from({ length: 18 }, () =>
      `<span style="height:${6 + Math.round(Math.random() * 20)}px"></span>`).join("");
    const div = document.createElement("div");
    div.className = "msg user voice-note";
    div.innerHTML = `<small>You · voice note</small>
      <div class="vn-row"><button type="button" class="vn-play" aria-label="Play voice note">▶</button>
      <span class="vn-bars">${bars}</span><span>${secs}s</span></div>
      ${url ? `<audio src="${url}" preload="metadata"></audio>` : "<small class='muted'>demo note</small>"}`;
    messagesEl.appendChild(div); messagesEl.scrollTop = messagesEl.scrollHeight;
    P.library.unshift({ id: uid(), name: `Voice note (${secs}s)${url ? "" : " — demo"}`, kind: "audio", sample: !url });
    save(); renderLibrary(); alien("talking", 1800);
    div.querySelector(".vn-play").addEventListener("click", () => {
      const audio = div.querySelector("audio");
      if (audio) { audio.play(); alien("listening", secs * 1000); }
      else toast("Demo voice note 🎙"); });
    
  }

  /* Attachments -> Library + chat card */
  $("#attachBtn")?.addEventListener("click", () => $("#attachInput")?.click());
  $("#attachInput")?.addEventListener("change", (e) => {
    const file = e.target.files[0]; if (!file) return;
    P.library.unshift({ id: uid(), name: file.name, kind: file.type.startsWith("image") ? "image" : file.type.startsWith("audio") ? "audio" : file.type.startsWith("video") ? "video" : "document" });
    save(); renderLibrary();
    if (messagesEl) { const div = document.createElement("div");
      div.className = "msg user"; div.innerHTML =
        `<small>You · attachment</small>📎 ${esc(file.name)} <span class="muted">(${(file.size / 1024).toFixed(1)} KB, saved to Library)</span>`;
      messagesEl.appendChild(div); messagesEl.scrollTop = messagesEl.scrollHeight; }
    alien("happy", 1600); toast("Attached & saved to Library 📎");
    e.target.value = "";
  });

  P.bgTasks.forEach(t=>{if(t.phase==="running"){t.phase="done";t.title=t.title+" (interrupted by reload)"}});
  window.RishuParity=Object.assign(window.RishuParity||{},{addLibrary:(name,kind)=>{P.library.unshift({id:uid(),name,kind:kind||"document"});save();renderLibrary()},
    delegate:(title)=>{if(typeof delegate==="function")delegate(title)}});
  document.addEventListener("rishu:3d-ready",()=>renderPersonality());
  renderFeed(); renderConnectors(); renderLibrary(); renderSpaces();
  renderIdeas(); renderPeople(); renderBgTasks(); renderPersonality();
  decorateMessages(); save();
})();
