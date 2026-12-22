"use strict";
/* Rishu production resilience layer — loaded synchronously in <head> so it
   can catch errors from every later (deferred) script. Friendly toast +
   capped on-device error log, crash-safe storage helpers, offline banner,
   keyboard escape/arrow-nav, and idle lazy-loading of the 3D character
   (Three.js CDN + character3d.js) so first paint never waits on WebGL.
   Nothing here sends data anywhere: the log stays in localStorage. */
(function () {
  var VERSION = "1.0.0-rc.3";
  var LOG_KEY = "rishu-error-log-v1";
  var LOG_MAX = 20;
  var TOAST_GAP_MS = 8000;
  var lastToastAt = 0;
  var pendingToast = null;

  /* ---------- crash-safe storage ---------- */
  function storageGet(key) {
    try { return window.localStorage.getItem(key); } catch (e) { return null; }
  }
  function storageSet(key, value) {
    try { window.localStorage.setItem(key, value); return true; }
    catch (e) { return false; } /* quota / private mode: app keeps running in-memory */
  }
  function safeParse(raw, fallback) {
    if (raw == null || raw === "") return fallback;
    try {
      var parsed = JSON.parse(raw);
      return parsed == null ? fallback : parsed;
    } catch (e) { return fallback; }
  }
  function readJSON(key, fallback) { return safeParse(storageGet(key), fallback); }
  function writeJSON(key, value) {
    try { return storageSet(key, JSON.stringify(value)); }
    catch (e) { return false; } /* circular refs etc. must never crash the app */
  }

  /* ---------- friendly toast (reuses #toast when present) ---------- */
  function showToast(message) {
    var toast = document.getElementById("toast");
    if (!toast) { pendingToast = message; return; }
    toast.textContent = message;
    toast.classList.add("show");
    window.clearTimeout(toast._rishuHide);
    toast._rishuHide = window.setTimeout(function () {
      toast.classList.remove("show");
    }, 4200);
  }
  function friendlyToast() {
    var now = Date.now();
    if (now - lastToastAt < TOAST_GAP_MS) return; /* never spam on error loops */
    lastToastAt = now;
    showToast("Aiyo, small hiccup — Rishu is still here. Your data on this device is safe.");
  }

  /* ---------- local error log (capped, truncated, never uploaded) ---------- */
  function logError(type, message, source) {
    try {
      var log = readJSON(LOG_KEY, []);
      if (!Array.isArray(log)) log = [];
      log.push({
        t: new Date().toISOString(),
        type: String(type || "error").slice(0, 40),
        message: String(message || "Unknown error").slice(0, 300),
        source: source ? String(source).slice(0, 200) : undefined,
        version: VERSION
      });
      writeJSON(LOG_KEY, log.slice(-LOG_MAX));
    } catch (e) { /* logging must never throw */ }
  }

  var BENIGN = /ResizeObserver loop|Non-Error promise rejection captured/i;
  window.addEventListener("error", function (event) {
    /* Resource load failures (img/script) arrive in capture phase with no
       message; log them quietly — the SVG/offline fallbacks cover the UI. */
    var target = event && event.target;
    if (target && target !== window && (target.tagName === "IMG" || target.tagName === "SCRIPT" || target.tagName === "LINK")) {
      logError("resource", "Failed to load " + (target.src || target.href || target.tagName));
      return;
    }
    var message = (event && event.message) || "Unknown error";
    if (BENIGN.test(message)) return;
    logError("error", message,
      event && event.filename ? event.filename + ":" + (event.lineno || 0) : undefined);
    friendlyToast(); /* swallow: app state is local, a reload is not forced */
  }, true);
  window.addEventListener("unhandledrejection", function (event) {
    var reason = event && event.reason;
    var message = (reason && reason.message) || String(reason || "Unhandled rejection");
    if (BENIGN.test(message)) return;
    logError("unhandledrejection", message);
    friendlyToast();
    if (event && event.preventDefault) event.preventDefault();
  });

  /* ---------- offline banner + reconnect note ---------- */
  function syncOnline() {
    var banner = document.getElementById("offlineBanner");
    var online = navigator.onLine !== false;
    if (banner) banner.hidden = online;
    document.body && document.body.classList.toggle("is-offline", !online);
    return online;
  }
  window.addEventListener("offline", syncOnline);
  window.addEventListener("online", function () {
    if (syncOnline()) showToast("Back online — Rishu reconnected ✓");
  });

  /* ---------- service-worker update notice (no forced reload) ---------- */
  if ("serviceWorker" in navigator) {
    var hadController = !!navigator.serviceWorker.controller;
    navigator.serviceWorker.addEventListener("controllerchange", function () {
      if (hadController) showToast("Rishu updated — reopen the app to use the latest version ✨");
      hadController = true;
    });
  }

  /* ---------- idle lazy-load of the 3D alien (non-critical) ---------- */
  function loadScript(src) {
    return new Promise(function (resolve, reject) {
      var s = document.createElement("script");
      s.src = src; s.async = true;
      if (src.indexOf("cdnjs.cloudflare.com") > -1) { s.integrity = "sha384-qOkzR5Ke/XkQxuGVJ9hpFEpDlcoLtWwVYhnJf06cLIZa2vaIptSqaubivErzmD5O"; s.crossOrigin = "anonymous"; }
      s.onload = resolve;
      s.onerror = function () { reject(new Error("Failed to load " + src)); };
      document.head.appendChild(s);
    });
  }
  function load3D() {
    if (window.Rishu3D) return;
    var conn = navigator.connection;
    if (conn && (conn.saveData || /2g/.test(conn.effectiveType || ""))) {
      logError("info", "3D skipped: data-saver / slow connection; SVG alien shown");
      return; /* character.svg fallback stays visible */
    }
    loadScript("https://cdnjs.cloudflare.com/ajax/libs/three.js/0.160.0/three.min.js")
      .then(function () { return loadScript("character3d.js"); })
      .then(function () {
        document.dispatchEvent(new CustomEvent("rishu:3d-ready"));
      })
      .catch(function (err) {
        logError("3d", err && err.message); /* SVG fallback remains — no crash */
      });
  }
  function schedule3D() {
    if ("requestIdleCallback" in window) {
      window.requestIdleCallback(load3D, { timeout: 2500 });
    } else {
      window.setTimeout(load3D, 600);
    }
  }
  if (document.readyState === "complete") schedule3D();
  else window.addEventListener("load", schedule3D, { once: true });

  /* ---------- keyboard: Escape closes overlays, arrows move in tab bars ---------- */
  document.addEventListener("keydown", function (event) {
    if (event.key === "Escape") {
      var drawer = document.getElementById("drawer");
      if (drawer && !drawer.hidden) {
        var close = document.getElementById("drawerClose");
        if (close) close.click(); /* reuses app.js focus-return */
        return;
      }
      var more = document.getElementById("moreSheet");
      if (more && !more.hidden) {
        var done = document.getElementById("moreClose");
        if (done) done.click();
      }
      return;
    }
    if (!/^(ArrowUp|ArrowDown|ArrowLeft|ArrowRight|Home|End)$/.test(event.key)) return;
    var tab = event.target && event.target.closest &&
      event.target.closest('[role="tab"]');
    if (!tab) return;
    var bar = tab.closest("nav, .seg-tabs, .bottom-nav");
    if (!bar) return;
    var tabs = Array.prototype.slice.call(bar.querySelectorAll('[role="tab"]'));
    var i = tabs.indexOf(tab);
    if (i < 0 || tabs.length < 2) return;
    event.preventDefault();
    var next = event.key === "Home" ? 0
      : event.key === "End" ? tabs.length - 1
      : (i + (/Down|Right/.test(event.key) ? 1 : -1) + tabs.length) % tabs.length;
    tabs[next].focus();
  });

  document.addEventListener("DOMContentLoaded", function () {
    syncOnline();
    document.querySelectorAll("[data-rishu-version]").forEach(function (el) {
      el.textContent = VERSION;
    });
    if (pendingToast) { showToast(pendingToast); pendingToast = null; }
  });

  window.RISHU_VERSION = VERSION;
  window.RishuResilience = {
    version: VERSION,
    safeParse: safeParse,
    readJSON: readJSON,
    writeJSON: writeJSON,
    storageGet: storageGet,
    storageSet: storageSet,
    logError: logError,
    showToast: showToast
  };
})();
