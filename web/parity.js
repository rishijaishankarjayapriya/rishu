"use strict";
/* Rishu parity layer — feed, connectors, vault/approvals, library, spaces,
   ideas, people, background tasks, check-ins, personality, voice notes,
   reactions, options and delegation cards. Original demo implementation;
   everything is local, connectors/vault are permission-state simulations. */
(function () {
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const uid = () => Math.random().toString(36).slice(2, 9);
  const KEY = "rishu-parity-v1";
  const seed = () => ({
    feedPrompt: "AI jobs, money skills, health, one useful idea a day",
    feed: [], connectors: {}, vault: [{ id: uid(), service: "GitHub", label: "Personal login" }],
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
      ["Morning voice briefing", "Rishu reads your day in 60 seconds"],
      ["Interview mock with Rishu", "Voice practice with instant feedback"],
      ["Auto follow-up drafts", "Approval-first drafts for pending threads"],
      ["Weekly money review", "Spending, savings and one small win"]]
      .map(([title, detail]) => ({ id: uid(), title, detail, acted: false, sample: true })),
    people: [{ id: uid(), name: "Amma", relation: "family", note: "Sample: call on Sundays", sample: true }],
    bgTasks: [], personality: { emoji: 2, pro: 2, speed: 1, checkin: true },
    accessories: {}, reactions: {}, mood: null
  });
  let P;
  try { P = Object.assign(seed(), JSON.parse(localStorage.getItem(KEY)) || {}); } catch { P = seed(); }
  const save = () => { try { localStorage.setItem(KEY, JSON.stringify(P)); } catch {} };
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
    const main = JSON.parse(localStorage.getItem("rishu-demo-v1") || "{}");
    const open = (main.tasks || []).filter((t) => !t.done).length;
    const goals = main.goals || [];
    P.feed = [
      { id: uid(), kind: "☀️ Briefing", title: "Your day at a glance",
        body: `${open} open task(s), ${goals.length} goal(s) in motion. Focus: ${P.feedPrompt}.` },
      { id: uid(), kind: "🎯 Insight", title: "Goal momentum",
        body: goals[0] ? `“${String(goals[0].title).replace(/^Sample:\s*/, "")}” is ${goals[0].progress}% there — one 25-minute block today.` : "Add a goal and Rishu will track momentum here." },
      { id: uid(), kind: "💡 Idea", title: "One useful idea",
        body: "Turn one repeated task into a template Rishu runs for you every time." },
      { id: uid(), kind: "🧠 Memory", title: "Working for you",
        body: `${(main.memories || []).length} memories, ${(main.reminders || []).length} reminders — all on this device.` }];
    save(); renderFeed();
  }
  function renderFeed() {
    const g = $("#feedGrid"); if (!g) return;
    if (!P.feed.length) genFeed();
    g.innerHTML = P.feed.map((u) => `<article class="card glass feed-card">
      <p class="eyebrow">${esc(u.kind)}</p><h3>${esc(u.title)}</h3><p class="muted">${esc(u.body)}</p>
      <div class="row"><button class="btn ghost small" data-feed-save="${u.id}">${u.saved ? "Saved ✓" : "Save"}</button>
      <button class="btn ghost small" data-feed-ask="${esc(u.title)}">Ask Rishu</button>
      <button class="icon-btn" data-feed-dismiss="${u.id}" aria-label="Dismiss">✕</button></div></article>`).join("");
    const fp = $("#feedPrompt"); if (fp && !fp.value) fp.value = P.feedPrompt;
  }
  $("#feedPromptForm")?.addEventListener("submit", (e) => { e.preventDefault();
    P.feedPrompt = $("#feedPrompt").value.trim() || P.feedPrompt; genFeed(); toast("Feed updated 📰"); });
  $("#briefingBtn")?.addEventListener("click", () => goChat("Plan my day"));
  $("#checkinBtn")?.addEventListener("click", () => {
    document.querySelector('[data-view="today"]')?.click(); alien("happy", 1800); toast("Epdi irukkeenga? Mood select pannunga 💚"); });

  /* ---------------- Connectors + vault + approvals ---------------- */
  const CONNECTORS = [
    ["gmail","Gmail","✉️","#d64541","Mail & productivity","Read mail · draft · send with approval"],
    ["calendar","Google Calendar","📅","#2f7fd0","Mail & productivity","Read events · create with approval"],
    ["drive","Google Drive","📁","#d99a2b","Mail & productivity","Search files · share with approval"],
    ["docs","Google Docs","📝","#2f7fd0","Mail & productivity","Read & draft documents"],
    ["rishu-mail","Rishu Mail","💌","#e4572e","Mail & productivity","Rishu's own mailbox · forward & send"],
    ["instagram","Instagram","📸","#e0526e","Social & messaging","Read profile · post with approval"],
    ["instagram-messages","Instagram Messages","💬","#c44fd6","Social & messaging","Read DMs · reply with approval"],
    ["facebook","Facebook","👍","#2f6fd0","Social & messaging","Posts, groups, Pages & Marketplace"],
    ["messenger","Messenger","🫧","#7c5cd6","Social & messaging","Read chats · send with approval"],
    ["threads","Threads","🧵","#555555","Social & messaging","Read feed · post with approval"],
    ["whatsapp","WhatsApp","🟢","#1faa59","Social & messaging","Read chats · send with approval"],
    ["youtube","YouTube","▶️","#d63a2e","Media & dev","Read channel · upload with approval"],
    ["spotify","Spotify","🎵","#1db954","Media & dev","Library · playlists · playback"],
    ["github","GitHub","🐙","#6e5494","Media & dev","Read repos · write with approval"],
    ["places","Places / Maps","📍","#159a7c","Life & travel","Places, hours, directions, traffic"],
    ["flights","Flights","✈️","#2f7fd0","Life & travel","Search & compare · book with approval"],
    ["hotels","Hotels","🏨","#b07d3c","Life & travel","Compare stays · book with approval"],
    ["opentable","OpenTable","🍽️","#d63a52","Life & travel","Find tables · reserve with approval"],
    ["ticketmaster","Ticketmaster","🎟️","#2f6fd0","Life & travel","Events & tickets · buy with approval"],
    ["uber","Uber","🚗","#333333","Life & travel","Rides & courier · book with approval"],
    ["wallet","Wallet / Payments","👛","#d99a2b","Money & commerce","Methods & limits · approve every payment"],
    ["shopify","Shopify","🛍️","#5a9e3d","Money & commerce","Store, products & orders"],
    ["stripe","Stripe","💳","#635bff","Money & commerce","Payments, invoices & payouts"],
    ["apple-health","Apple Health","❤️","#e0526e","Health","Activity, sleep & workouts (iPhone)"],
    ["health-connect","Health Connect","💚","#159a7c","Health","Activity, sleep & workouts (Android)"],
    ["onepassword","1Password","🔐","#2f6fd0","Security & network","Saved logins for approved sign-ins"],
    ["tailscale","Tailscale","🌐","#555555","Security & network","Reach your private devices securely"]]
    .map(([id,name,icon,color,cat,scopes])=>({id,name,icon,color,cat,scopes}));
  window.RishuConnectors = CONNECTORS;
  let connectorQuery = "", pendingConnector = null;
  function renderConnectors() {
    const g = $("#connectorGrid"); if (!g) return;
    const q = connectorQuery.toLowerCase();
    const shown = CONNECTORS.filter((c) => !q ||
      (c.name + " " + c.cat + " " + c.scopes).toLowerCase().includes(q));
    const onCount = CONNECTORS.filter((c) => P.connectors[c.id]).length;
    const count = $("#connectorCount");
    if (count) count.textContent = `${onCount} connected · ${CONNECTORS.length} available`;
    g.innerHTML = shown.length ? shown.map((c) => {
      const on = !!P.connectors[c.id];
      return `<article class="card glass connector-card${on ? " is-on" : ""}" style="--c:${c.color}">
        <div class="connector-head">
          <span class="connector-ico" aria-hidden="true">${RishuIcon(c.icon)}</span>
          <div><p class="connector-cat">${esc(c.cat)}</p><h3>${esc(c.name)}</h3></div>
          <span class="pill${on ? " on" : ""}" style="margin-left:auto">${on ? '<span class="status-dot-sm"></span> Connected (demo)' : "Not connected"}</span>
        </div>
        <p class="muted">${esc(c.scopes)}</p>
        <div class="row"><button class="btn ${on ? "ghost" : "primary"} small" data-connector="${c.id}">${on ? "Disconnect" : "Connect"}</button>
        ${on ? `<button class="btn ghost small" data-connector-use="${esc(c.name)}">Ask Rishu to use it</button>` : ""}</div></article>`;
    }).join("")
    : `<article class="card glass"><h3>🌱 No connector matches</h3><p class="muted">Try “mail”, “music”, “health” or “flights” — all ${CONNECTORS.length} connectors are listed here.</p></article>`;
    const v = $("#vaultList");
    if (v) v.innerHTML = P.vault.length ? P.vault.map((e) =>
      `<li><span>🔐 <strong>${esc(e.service)}</strong> · ${esc(e.label)}</span><span class="tag">•••• protected</span></li>`).join("")
      : `<li><span class="muted">No logins saved yet.</span></li>`;
    const a = $("#approvalList");
    if (a) { const pending = P.approvals.filter((x) => x.decided === null);
      a.innerHTML = pending.length ? pending.map((x) => `<li class="approval-item"><span>
        <strong>${esc(x.action)}</strong><br><small class="muted">${esc(x.detail)} · risk: ${esc(x.risk)}</small></span>
        <button class="btn primary small" data-approve-card="${x.id}">Approve</button>
        <button class="btn ghost small" data-decline-card="${x.id}">Decline</button></li>`).join("")
        : `<li><span class="muted">Nothing waiting. Rishu asks before every external action.</span></li>`; }
  }
  $("#connectorSearch")?.addEventListener("input", (e) => {
    connectorQuery = e.target.value; renderConnectors(); });
  /* Connect demo flow: permission sheet -> confirm -> connected state */
  function openConnectorModal(c) {
    pendingConnector = c;
    const m = $("#connectorModal"); if (!m) return;
    $("#connectorModalIcon").innerHTML = RishuIcon(c.icon);
    $("#connectorModalIcon").style.setProperty("--c", c.color);
    $("#connectorModalTitle").textContent = `Connect ${c.name}`;
    $("#connectorModalText").textContent =
      `Rishu will be able to help with ${c.name} — always with your permission, and external actions still wait for your approval.`;
    $("#connectorModalScopes").innerHTML = c.scopes.split("·").map((sc) =>
      `<li>${esc(sc.trim())}</li>`).join("") +
      `<li>Disconnect anytime — access stops immediately</li>`;
    m.hidden = false; $("#connectorModalConfirm").focus();
  }
  function closeConnectorModal() { const m = $("#connectorModal"); if (m) m.hidden = true; pendingConnector = null; }
  $("#connectorModalCancel")?.addEventListener("click", closeConnectorModal);
  $("#connectorModal")?.addEventListener("click", (e) => { if (e.target.id === "connectorModal") closeConnectorModal(); });
  document.addEventListener("keydown", (e) => { if (e.key === "Escape") closeConnectorModal(); });
  $("#connectorModalConfirm")?.addEventListener("click", () => {
    if (!pendingConnector) return;
    P.connectors[pendingConnector.id] = true; save(); renderConnectors();
    celebrate(); toast(`${pendingConnector.name} connected (demo) 🔌 Real sign-in connects at launch`);
    closeConnectorModal(); });
  $("#vaultForm")?.addEventListener("submit", (e) => { e.preventDefault();
    const v = $("#vaultService").value.trim(); if (!v) return;
    P.vault.push({ id: uid(), service: v, label: "Saved via secure page (demo)" });
    $("#vaultService").value = ""; save(); renderConnectors();
    toast("Label saved — password only via secure page 🔐"); });

  /* ---------------- Library / spaces / ideas / people ---------------- */
  const KIND_ICON = { document: "📄", audio: "🎙️", image: "🖼️", file: "📁", note: "📝", space: "✨" };
  function renderLibrary() {
    const l = $("#libraryList"); if (!l) return;
    l.innerHTML = P.library.length ? P.library.map((i) => `<li>
      <span>${KIND_ICON[i.kind] || "📁"} ${esc(i.name)}</span>${i.sample ? '<span class="tag">Sample</span>' : ""}
      <button class="icon-btn" data-lib-del="${i.id}" aria-label="Remove">✕</button></li>`).join("")
      : `<li><span class="muted">Nothing here yet — attach a file in chat.</span></li>`;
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
      <div class="row"><button class="btn primary small" data-space-open="${s.id}">Open</button>
      <button class="btn ghost small" data-space-add="${s.id}">+ Log entry</button></div></article>`).join("");
  }
  $("#spaceForm")?.addEventListener("submit", (e) => { e.preventDefault();
    const v = $("#spaceInput").value.trim(); if (!v) return;
    P.spaces.unshift({ id: uid(), name: v, icon: "✨", desc: "Custom space drafted by Rishu (demo)", count: 0 });
    $("#spaceInput").value = ""; save(); renderSpaces(); celebrate(); toast("Space created ✨"); });

  function renderIdeas() {
    const g = $("#ideasGrid"); if (!g) return;
    g.innerHTML = P.ideas.map((i) => `<article class="card glass">
      <p class="eyebrow">💡 Idea${i.acted ? " · tried ✓" : ""}</p><h3>${esc(i.title)}</h3>
      <p class="muted">${esc(i.detail)}</p>
      <div class="row"><button class="btn primary small" data-idea-try="${i.id}">Try it</button>
      <button class="icon-btn" data-idea-del="${i.id}" aria-label="Dismiss idea">✕</button></div></article>`).join("");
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
      <button class="icon-btn" data-person-del="${p.id}" aria-label="Forget person">✕</button></li>`).join("")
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
    const task = { id: uid(), title, phase: "running", step: 0,
      steps: ["Understand request", "Gather context", "Prepare result", "Verify before reporting"] };
    P.bgTasks.unshift(task); save(); renderBgTasks(); alien("thinking");
    const tick = () => { task.step++;
      if (task.step >= task.steps.length) { task.phase = "done"; save(); renderBgTasks();
        celebrate(); toast(`Done: ${title} ✅ (demo — no external action)`); return; }
      save(); renderBgTasks(); setTimeout(tick, 1400); };
    setTimeout(tick, 1400);
    return task;
  }
  $("#delegateBtn")?.addEventListener("click", () =>
    delegate("Prepare today's follow-ups"));
  window.RishuParity = { delegate, state: P };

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
    if ((b = on("[data-feed-save]"))) { const u = P.feed.find((x) => x.id === b.dataset.feedSave);
      if (u) { u.saved = !u.saved; save(); renderFeed(); } }
    else if ((b = on("[data-feed-dismiss]"))) { P.feed = P.feed.filter((x) => x.id !== b.dataset.feedDismiss); save(); renderFeed(); }
    else if ((b = on("[data-feed-ask]"))) goChat("Tell me more: " + b.dataset.feedAsk);
    else if ((b = on("[data-connector]"))) { const id = b.dataset.connector;
      if (P.connectors[id]) { P.connectors[id] = false; save(); renderConnectors(); toast("Disconnected"); }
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
          <div class="row"><button class="btn primary small" data-space-add="${s.id}">+ Log entry</button>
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
      const bar = document.createElement("div");
      bar.className = "reactions";
      bar.innerHTML = ["❤️", "🔥", "👍", "😂"].map((em) =>
        `<button type="button" data-react="${em}" data-msg="${idx}" aria-label="React ${em}">${em}</button>`).join("") +
        (P.reactions[idx] ? `<span class="reacted">${P.reactions[idx]}</span>` : "");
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
  });

  /* Voice notes: real recording when available, simulated waveform otherwise */
  let recorder = null, chunks = [], recStart = 0;
  $("#voiceNoteBtn")?.addEventListener("click", async () => {
    const btn = $("#voiceNoteBtn");
    if (recorder && recorder.state === "recording") { recorder.stop(); return; }
    alien("listening");
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      recorder = new MediaRecorder(stream); chunks = []; recStart = Date.now();
      btn.textContent = "⏹"; btn.classList.add("recording"); toast("Recording voice note… tap ⏹ to send");
      recorder.ondataavailable = (ev) => chunks.push(ev.data);
      recorder.onstop = () => {
        stream.getTracks().forEach((t) => t.stop());
        btn.textContent = "🎙"; btn.classList.remove("recording");
        const secs = Math.max(1, Math.round((Date.now() - recStart) / 1000));
        const url = URL.createObjectURL(new Blob(chunks, { type: recorder.mimeType || "audio/webm" }));
        addVoiceNote(url, secs);
      };
      recorder.start();
    } catch {
      btn.textContent = "🎙";
      toast("Mic unavailable — sending a demo voice note 🎙");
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
    P.library.unshift({ id: uid(), name: `Voice note (${secs}s)`, kind: "audio" });
    save(); renderLibrary(); alien("talking", 1800);
    div.querySelector(".vn-play").addEventListener("click", () => {
      const audio = div.querySelector("audio");
      if (audio) { audio.play(); alien("listening", secs * 1000); }
      else toast("Demo voice note 🎙"); });
    setTimeout(() => goChat(""), 0);
  }

  /* Attachments -> Library + chat card */
  $("#attachBtn")?.addEventListener("click", () => $("#attachInput")?.click());
  $("#attachInput")?.addEventListener("change", (e) => {
    const file = e.target.files[0]; if (!file) return;
    P.library.unshift({ id: uid(), name: file.name, kind: file.type.startsWith("image") ? "image" : "document" });
    save(); renderLibrary();
    if (messagesEl) { const div = document.createElement("div");
      div.className = "msg user"; div.innerHTML =
        `<small>You · attachment</small>📎 ${esc(file.name)} <span class="muted">(${(file.size / 1024).toFixed(1)} KB, saved to Library)</span>`;
      messagesEl.appendChild(div); messagesEl.scrollTop = messagesEl.scrollHeight; }
    alien("happy", 1600); toast("Attached & saved to Library 📎");
    e.target.value = "";
  });

  renderFeed(); renderConnectors(); renderLibrary(); renderSpaces();
  renderIdeas(); renderPeople(); renderBgTasks(); renderPersonality();
  decorateMessages(); save();
})();
