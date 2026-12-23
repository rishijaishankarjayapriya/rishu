"use strict";
/* Rishu account — local-only login/signup (no backend yet).
   Accounts live in this browser's localStorage; the registered
   email/phone is what payment, access codes and certificates tie to.
   Passwords are stored as a salted SHA-256 hash, never in plain text.
   This file is external (not inline) because the page CSP blocks
   inline scripts — an inline copy would silently never run. */
(function () {
  var APP = "rishu", UK = APP + "-users", SK = APP + "-session";
  var root = document.getElementById(APP + "Auth");
  function $(id) { return document.getElementById(id); }
  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }
  function msg(t) { var m = $(APP + "AuthMsg"); if (m) m.textContent = t; }
  function users() {
    try {
      var u = JSON.parse(localStorage.getItem(UK) || "[]");
      return Array.isArray(u) ? u.filter(function (x) {
        return x && typeof x === "object" && typeof x.email === "string";
      }) : [];
    } catch (e) { return []; }
  }
  function saveUsers(u) {
    try { localStorage.setItem(UK, JSON.stringify(u)); return true; }
    catch (e) { return false; }
  }
  function session() {
    try {
      var s = JSON.parse(localStorage.getItem(SK) || "null");
      if (!s || typeof s !== "object") return null;
      /* Sessions expire after 90 days so a shared device does not stay
         logged in forever. Guest sessions have no expiry. */
      if (s.email && s.at && Date.now() - s.at > 90 * 864e5) {
        localStorage.removeItem(SK); return null;
      }
      return s;
    } catch (e) { return null; }
  }
  function setSession(u) {
    u.at = Date.now();
    try { localStorage.setItem(SK, JSON.stringify(u)); } catch (e) {}
    window[APP + "User"] = u;
    draw();
    document.dispatchEvent(new CustomEvent(APP + "-login", { detail: u }));
  }
  function sha(x) {
    if (!window.crypto || !crypto.subtle) return Promise.reject(new Error("no-crypto"));
    return crypto.subtle.digest("SHA-256", new TextEncoder().encode(String(x)))
      .then(function (b) {
        return Array.from(new Uint8Array(b)).map(function (v) {
          return v.toString(16).padStart(2, "0");
        }).join("");
      });
  }
  function normPhone(p) {
    p = String(p || "").replace(/\D/g, "");
    if (p.length === 12 && p.indexOf("91") === 0) p = p.slice(2);
    if (p.length === 11 && p.charAt(0) === "0") p = p.slice(1);
    return p;
  }
  function validPhone(p) { return /^[6-9][0-9]{9}$/.test(normPhone(p)); }
  function validEmail(e) {
    e = String(e || "").trim();
    return e.length <= 254 && /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(e);
  }
  function draw() {
    if (!root) return;
    var s = session(), st = $(APP + "AuthStatus"), forms = $(APP + "AuthForms");
    if (!st || !forms) return;
    if (s && s.email) {
      st.innerHTML = "✅ Logged in: <b>" + esc(s.name) + "</b> · " + esc(s.email) +
        " · " + esc(s.phone) +
        ' <button type="button" id="' + APP + 'Logout" style="margin-left:8px;padding:7px 14px;min-height:44px;border-radius:99px;border:2px solid #a98fe0;background:transparent;color:#f4f1ff;font-weight:900;cursor:pointer">Logout</button>';
      forms.style.display = "none";
      var out = $(APP + "Logout");
      if (out) out.onclick = function () {
        try { localStorage.removeItem(SK); } catch (e) {}
        window[APP + "User"] = null;
        draw();
        msg("Logged out. Account illaamaye Rishu use pannalam.");
        document.dispatchEvent(new CustomEvent(APP + "-logout"));
      };
    } else {
      st.textContent = s && s.guest
        ? "Account optional — signup panna payment unga email-ku tied aagum."
        : "Login / Signup pannunga — payment, access code, certificate unga registered email-ku dhaan pogum.";
      forms.style.display = "";
    }
  }
  window[APP + "User"] = session();
  window.RishuAuth = {
    validEmail: validEmail, validPhone: validPhone, normPhone: normPhone,
    session: session, draw: draw
  };
  if (!root) return;

  root.querySelectorAll("[data-atab]").forEach(function (b) {
    b.onclick = function () {
      root.querySelectorAll("[data-aform]").forEach(function (f) {
        f.style.display = f.getAttribute("data-aform") === b.getAttribute("data-atab") ? "" : "none";
      });
      root.querySelectorAll("[data-atab]").forEach(function (x) {
        x.style.background = "transparent"; x.style.color = "#f4f1ff";
        x.setAttribute("aria-pressed", "false");
      });
      b.style.background = "#ffd98a"; b.style.color = "#2a2350";
      b.setAttribute("aria-pressed", "true");
    };
  });
  var guest = $(APP + "Guest");
  if (guest) guest.onclick = function () {
    setSession({ guest: true, name: "Guest" });
    msg("Account illaamaye ellame try pannalam.");
  };
  var loginForm = root.querySelector('[data-aform="login"]');
  if (loginForm) loginForm.onsubmit = function (e) {
    e.preventDefault();
    var f = new FormData(e.target);
    var id = String(f.get("id") || "").trim().toLowerCase();
    var pw = String(f.get("pw") || "");
    var phone = normPhone(id);
    var u = users().find(function (x) {
      return x.email === id || (validPhone(phone) && x.phone === phone);
    });
    if (!u) { msg("⚠️ Account kandupudikala — signup pannunga."); return; }
    /* New accounts hash salt|email|password; older local accounts used
       email|password, so fall back to that for a smooth migration. */
    var attempt = u.salt ? sha(u.salt + "|" + u.email + "|" + pw)
                         : sha(u.email + "|" + pw);
    attempt.then(function (hash) {
      if (u.pwHash !== hash) { msg("⚠️ Password thappu."); return; }
      setSession({ name: u.name, phone: u.phone, email: u.email });
      msg("✅ Welcome " + u.name + "!");
    }).catch(function () {
      msg("⚠️ Indha browser-la secure login mudiyala (HTTPS venum). Account illaamaye try pannunga.");
    });
  };
  var signupForm = root.querySelector('[data-aform="signup"]');
  if (signupForm) signupForm.onsubmit = function (e) {
    e.preventDefault();
    var f = new FormData(e.target);
    var name = String(f.get("name") || "").trim().slice(0, 80);
    var phone = normPhone(f.get("phone"));
    var email = String(f.get("email") || "").trim().toLowerCase();
    var pw = String(f.get("pw") || "");
    if (name.length < 2) { msg("⚠️ Name correct-aa podunga."); return; }
    if (!validPhone(phone)) { msg("⚠️ Correct Indian mobile number podunga (10-digit, 6-9 start)."); return; }
    if (!validEmail(email)) { msg("⚠️ Correct email podunga."); return; }
    if (pw.length < 6) { msg("⚠️ Password min 6 characters."); return; }
    var us = users();
    if (us.some(function (x) { return x.email === email || x.phone === phone; })) {
      msg("⚠️ Indha email/phone already registered — login pannunga."); return;
    }
    var salt = Array.from(crypto.getRandomValues(new Uint8Array(8)))
      .map(function (v) { return v.toString(16).padStart(2, "0"); }).join("");
    sha(salt + "|" + email + "|" + pw).then(function (hash) {
      us.push({ name: name, phone: phone, email: email, salt: salt,
                pwHash: hash, at: Date.now() });
      if (!saveUsers(us)) {
        msg("⚠️ Device storage full — account save panna mudiyala."); return;
      }
      setSession({ name: name, phone: phone, email: email });
      msg("✅ Signup done — welcome " + name + "!");
    }).catch(function () {
      msg("⚠️ Indha browser-la secure signup mudiyala (HTTPS venum). Account illaamaye try pannunga.");
    });
  };
  /* Account entry points elsewhere in the UI jump here. */
  document.addEventListener("click", function (e) {
    if (!e.target.closest("[data-account]")) return;
    var nav = document.querySelector('#nav [data-view="plans"]');
    if (nav) nav.click();
    setTimeout(function () {
      root.scrollIntoView({ behavior: "smooth", block: "start" });
    }, 60);
  });
  draw();
})();
