"use strict";
/* Rishu zero-cost upgrade layer: personality that actually changes
   replies, modal focus trap, reminder notifications, library file
   content, spaces mini-app templates, data import, daily feed refresh,
   free-LLM status. Everything on-device / free-tier only; honest
   states when a capability needs the owner's free backend. */
(function () {
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const esc = (s) => String(s).replace(/[&<>\"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const readJSON = (k, d) => { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch { return d; } };
  const toast = (m) => { const t = $("#toast"); if (!t) return; t.textContent = m; t.classList.add("show");
    clearTimeout(t._h); t._h = setTimeout(() => t.classList.remove("show"), 3200); };

  /* ---------- Personality sliders actually affect replies ---------- */
  const EMOJI_RE = /[\u{1F300}-\u{1FAFF}\u{2600}-\u{27BF}\u{FE0F}]/gu;
  function personality() {
    const p = (readJSON("rishu-parity-v1", {}) || {}).personality || {};
    const tone = (readJSON("rishu-demo-v1", {}) || {}).settings?.tone || "";
    return { emoji: Number(p.emoji ?? 2), pro: Number(p.pro ?? 2),
             speed: Number(p.speed ?? 1), checkin: p.checkin !== false, tone };
  }
  window.RishuPersonality = {
    apply(text) {
      let out = String(text || "");
      const p = personality();
      if (p.emoji === 0) out = out.replace(EMOJI_RE, "").replace(/\s{2,}/g, " ").trim();
      else if (p.emoji === 1) { let seen = false;
        out = out.replace(EMOJI_RE, (m) => { if (seen) return ""; seen = true; return m; }); }
      else if (p.emoji === 3 && !/[\u{1F300}-\u{1FAFF}\u{2600}-\u{27BF}]/u.test(out)) out += " ✨";
      if (/Calm/i.test(p.tone)) out = out.split("\n").slice(0, 4).join("\n");
      if (/Energetic/i.test(p.tone) && !/^(Super|Vaa|Let's go)/i.test(out))
        out = "Vaa daa, " + out.charAt(0).toLowerCase() + out.slice(1);
      if (p.pro >= 3) out += "\nAdutha step naane plan panni vekkava? Sollu, start pannidalam.";
      else if (p.pro === 2) out += "\nVenumna adutha step-um plan pannidalam.";
      return out;
    },
    current: personality,
  };

  /* ---------- Accessibility: focus trap + Escape for dialogs ---------- */
  const FOCUSABLE = 'a[href],button:not([disabled]),input:not([disabled]),select,textarea,[tabindex]:not([tabindex="-1"])';
  function openDialog() {
    return $$('[role="dialog"][aria-modal="true"]').filter((d) => !d.hidden).pop() || null;
  }
  document.addEventListener("keydown", (e) => {
    const dlg = openDialog(); if (!dlg) return;
    if (e.key === "Escape") {
      const closer = dlg.querySelector('[id$="Close"],[data-close],.icon-btn');
      if (closer) closer.click(); else dlg.hidden = true;
      return;
    }
    if (e.key !== "Tab") return;
    const items = $$(FOCUSABLE, dlg).filter((el) => el.offsetParent !== null);
    if (!items.length) return;
    const first = items[0], last = items[items.length - 1];
    if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
    else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
    else if (!dlg.contains(document.activeElement)) { e.preventDefault(); first.focus(); }
  });

  /* ---------- Reminder notifications (on-device, app-open honest) --- */
  const firedKey = "rishu-reminders-fired";
  function checkReminders() {
    const st = readJSON("rishu-demo-v1", {}) || {};
    const now = new Date();
    const hhmm = String(now.getHours()).padStart(2, "0") + ":" + String(now.getMinutes()).padStart(2, "0");
    const today = now.getFullYear() + "-" + String(now.getMonth() + 1).padStart(2, "0") +
      "-" + String(now.getDate()).padStart(2, "0");
    const fired = readJSON(firedKey, {});
    Object.keys(fired).forEach((k) => { if (k.slice(0, 10) < today) delete fired[k]; });
    let changed = false;
    (Array.isArray(st.reminders) ? st.reminders : []).forEach((r) => {
      if (!r || r.sample || r.time !== hhmm) return;
      const key = today + "|" + r.id;
      if (fired[key]) return;
      fired[key] = 1; changed = true;
      const title = "Rishu reminder ⏰", body = String(r.text || "Reminder");
      if ("Notification" in window && Notification.permission === "granted") {
        if (navigator.serviceWorker?.ready)
          navigator.serviceWorker.ready.then((reg) => reg.showNotification(title, { body, icon: "icons/icon.svg" })).catch(() => new Notification(title, { body }));
        else new Notification(title, { body });
      }
      toast("⏰ " + body);
      if (navigator.vibrate) navigator.vibrate([80, 40, 80]);
    });
    if (changed) { try { localStorage.setItem(firedKey, JSON.stringify(fired)); } catch {} }
  }
  setInterval(checkReminders, 30000);
  document.addEventListener("visibilitychange", () => { if (!document.hidden) checkReminders(); });
  const reminderForm = $("#reminderForm");
  if (reminderForm && "Notification" in window) {
    const btn = document.createElement("button");
    btn.type = "button"; btn.className = "btn ghost small"; btn.id = "notifyBtn";
    const label = () => btn.textContent = Notification.permission === "granted"
      ? "🔔 Notifications on" : "🔔 Enable reminder notifications";
    label();
    btn.addEventListener("click", async () => {
      const perm = await Notification.requestPermission();
      label();
      toast(perm === "granted" ? "Notifications on — reminder time-la solluven 🔔"
        : "Notification permission illa — app open-la toast dhaan varum");
      checkReminders();
    });
    reminderForm.after(btn);
    const note = document.createElement("p");
    note.className = "muted small";
    note.textContent = "Reminders fire on this device while Rishu is open or installed; no server, no cost.";
    btn.after(note);
  }

  /* ---------- Library: keep small file content, open/download ------- */
  const MAX_CONTENT = 300 * 1024;
  $("#attachInput")?.addEventListener("change", (e) => {
    const file = e.target.files && e.target.files[0]; if (!file) return;
    const P = window.RishuParity?.state; if (!P) return;
    const item = P.library.find((i) => i && i.name === file.name && !i.content);
    if (!item) return;
    if (file.size > MAX_CONTENT) { item.note = "Name only — file too large to store on device"; }
    else {
      const reader = new FileReader();
      reader.onload = () => { item.content = String(reader.result); item.mime = file.type || "text/plain";
        window.RishuParity.save(); decorateLibrary(); toast("File content saved in Library 📚"); };
      if (/^(text\/|application\/json)/.test(file.type) || /\.(txt|md|csv|json)$/i.test(file.name))
        reader.readAsText(file);
      else reader.readAsDataURL(file);
      return;
    }
    window.RishuParity.save(); decorateLibrary();
  });
  function decorateLibrary() {
    const P = window.RishuParity?.state; const list = $("#libraryList");
    if (!P || !list) return;
    $$("li", list).forEach((li, idx) => {
      const item = P.library[idx];
      if (!item || li.querySelector("[data-lib-open]")) return;
      if (item.content) {
        const b = document.createElement("button");
        b.className = "btn ghost small"; b.textContent = "Open";
        b.dataset.libOpen = item.id;
        li.appendChild(b);
      } else if (item.note) {
        const s = document.createElement("span");
        s.className = "muted small"; s.textContent = item.note; li.appendChild(s);
      }
    });
  }
  document.addEventListener("click", (e) => {
    const b = e.target.closest("[data-lib-open]"); if (!b) return;
    const item = window.RishuParity?.state.library.find((i) => i.id === b.dataset.libOpen);
    if (!item?.content) return;
    const isData = item.content.startsWith("data:");
    const blob = isData ? null : new Blob([item.content], { type: item.mime || "text/plain" });
    const url = isData ? item.content : URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url; a.download = item.name; a.target = "_blank"; a.rel = "noopener";
    document.body.appendChild(a); a.click(); a.remove();
    if (blob) setTimeout(() => URL.revokeObjectURL(url), 4000);
  });
  const libList = $("#libraryList");
  if (libList) new MutationObserver(decorateLibrary).observe(libList, { childList: true });
  decorateLibrary();

  /* ---------- Spaces mini-app templates ------------------------------ */
  const TEMPLATES = [
    ["habit", "🌱 Habit Tracker", "Daily check-in + streak", "Check in today"],
    ["budget", "💰 Budget Buddy", "Log spend, see total", "Add spend ₹"],
    ["study", "📚 Study Planner", "Sessions + minutes", "Log study minutes"],
    ["workout", "🏋️ Workout Log", "Sets + streak", "Log workout"],
    ["jobs", "🎯 Job Hunt Board", "Applications + status", "Add application"],
    ["content", "🎬 Content Studio", "Ideas + posting plan", "Add content idea"],
  ];
  const spacesGrid = $("#spacesGrid");
  if (spacesGrid) {
    const bar = document.createElement("div");
    bar.className = "row"; bar.id = "spaceTemplates";
    bar.innerHTML = '<span class="muted small">Templates:</span>' + TEMPLATES.map(([id, name]) =>
      `<button type="button" class="btn ghost small" data-space-template="${id}">${esc(name)}</button>`).join("");
    spacesGrid.before(bar);
  }
  document.addEventListener("click", (e) => {
    const t = e.target.closest("[data-space-template]");
    const P = window.RishuParity?.state;
    if (t && P) {
      const tpl = TEMPLATES.find((x) => x[0] === t.dataset.spaceTemplate);
      if (!tpl) return;
      P.spaces.unshift({ id: Math.random().toString(36).slice(2, 9), name: tpl[1].replace(/^\S+\s/, ""),
        icon: tpl[1].split(" ")[0], desc: tpl[2], count: 0, template: tpl[0], entries: [] });
      window.RishuParity.save(); window.RishuParity.renderSpaces();
      toast(tpl[1] + " space ready ✨ Open panni use pannunga");
      return;
    }
    const add = e.target.closest("[data-space-entry-add]");
    if (add && P) {
      const space = P.spaces.find((s) => s.id === add.dataset.spaceEntryAdd);
      const input = $("#spaceEntryInput");
      const value = input?.value.trim(); if (!space || !value) return;
      space.entries = space.entries || [];
      const _d = new Date();
      space.entries.unshift({ text: value, at: _d.getFullYear() + "-" +
        String(_d.getMonth() + 1).padStart(2, "0") + "-" + String(_d.getDate()).padStart(2, "0") });
      space.count = space.entries.length;
      window.RishuParity.save(); window.RishuParity.renderSpaces();
      renderSpaceDetail(space); toast("Saved in " + space.name + " ✅");
      return;
    }
    const open = e.target.closest("[data-space-open]");
    if (open && P) {
      const space = P.spaces.find((s) => s.id === open.dataset.spaceOpen);
      if (space) setTimeout(() => renderSpaceDetail(space), 60);
    }
  });
  function renderSpaceDetail(space) {
    const d = $("#spaceDetail"); if (!d) return;
    const tpl = TEMPLATES.find((x) => x[0] === space.template);
    const entries = (Array.isArray(space.entries) ? space.entries : [])
      .filter((en) => en && typeof en === "object");
    let summary = entries.length + " entries";
    if (space.template === "budget") {
      const total = entries.reduce((sum, en) => sum + (parseFloat(String(en.text).replace(/[^0-9.]/g, "")) || 0), 0);
      summary = "Total logged: ₹" + total.toLocaleString("en-IN");
    } else if (space.template === "habit" || space.template === "workout") {
      const days = new Set(entries.map((en) => en.at)).size;
      summary = days + " active day(s) · " + entries.length + " check-ins";
    } else if (space.template === "study") {
      const mins = entries.reduce((sum, en) => sum + (parseFloat(String(en.text).replace(/[^0-9.]/g, "")) || 0), 0);
      summary = mins + " study minutes logged";
    }
    d.hidden = false;
    d.innerHTML = `<p class="eyebrow">Space${tpl ? " · " + esc(tpl[1]) : ""}</p><h3>${esc(space.name)}</h3>
      <p class="muted">${esc(space.desc || "")}</p><p><strong>${esc(summary)}</strong></p>
      <div class="row"><input id="spaceEntryInput" placeholder="${esc(tpl ? tpl[3] : "Add entry")}" aria-label="Space entry">
      <button class="btn primary small" data-space-entry-add="${esc(space.id)}">Add</button></div>
      <ul>${entries.slice(0, 12).map((en) => `<li>${esc(en.text || "")} <span class="muted small">${esc(en.at || "")}</span></li>`).join("") || '<li class="muted">No entries yet.</li>'}</ul>`;
  }

  /* ---------- Import my data (pair with export) ---------------------- */
  const exportBtn = $("#exportBtn");
  if (exportBtn) {
    const input = document.createElement("input");
    input.type = "file"; input.accept = "application/json,.json"; input.hidden = true; input.id = "importInput";
    const btn = document.createElement("button");
    btn.className = "btn ghost"; btn.id = "importBtn"; btn.textContent = "Import my data";
    exportBtn.after(btn); btn.after(input);
    btn.addEventListener("click", () => input.click());
    input.addEventListener("change", async () => {
      const file = input.files && input.files[0]; if (!file) return;
      try {
        if (file.size > 2 * 1024 * 1024) throw new Error("too large");
        const data = JSON.parse(await file.text());
        const plain = (v) => v && typeof v === "object" && !Array.isArray(v);
        if (!plain(data) || (!plain(data.app) && !plain(data.parity)))
          throw new Error("not a Rishu export");
        if (!confirm("Import panna current device data replace aagum. Continue?")) return;
        const plain2 = (v) => v && typeof v === "object" && !Array.isArray(v);
        if (plain2(data.app)) localStorage.setItem("rishu-demo-v1", JSON.stringify(data.app));
        if (plain2(data.parity)) localStorage.setItem("rishu-parity-v1", JSON.stringify(data.parity));
        toast("Import mudinjiduchu ✅ Reload aagudhu…");
        setTimeout(() => location.reload(), 700);
      } catch { toast("Import file sari illa — Rishu export JSON dhaan venum"); }
      input.value = "";
    });
  }

  /* ---------- Daily feed refresh + free-LLM status ------------------- */
  const _now = new Date();
  const today = _now.getFullYear() + "-" + String(_now.getMonth() + 1).padStart(2, "0") +
    "-" + String(_now.getDate()).padStart(2, "0");
  const P = window.RishuParity?.state;
  if (P && P.feedDate !== today && !P.feedCleared) {
    P.feedDate = today;
    if (window.RishuParity.genFeed) window.RishuParity.genFeed();
    window.RishuParity.save?.();
  }
  const llmEl = $("#llmStatus");
  const backend = (localStorage.getItem("rishu-backend-url") || "").replace(/\/$/, "");
  if (llmEl && backend && window.fetch) {
    fetch(backend + "/llm/status").then((r) => r.json()).then((d) => {
      llmEl.textContent = d.any_configured
        ? "Free-tier LLM ready (" + (Array.isArray(d.providers) ? d.providers : []).filter((p) => p && p.configured).map((p) => p.id).join(", ") + ", ₹0)"
        : "Backend connected, free LLM key innum illa — local replies (₹0)";
    }).catch(() => { llmEl.textContent = "Backend reach aagala — local replies (₹0)"; });
  }
  checkReminders();
})();
