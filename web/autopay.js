/* Rishu payment -> access (Plus / Pro): FamApp email auto-verification.
 *
 * Same zero-cost system as Agent Bazaar / Tech Career Studio / KadaiMate:
 * checkout creates order ID + unique-paise amount (Plus ₹299.xx / Pro
 * ₹699.xx) -> customer pays exact amount by UPI to 9047070597@fam ->
 * submits email + 12-digit UTR (Pending Verification, no access) ->
 * sends structured PAYVERIFY email record to rishijayapriya@gmail.com ->
 * 5-minute check matches FamApp alert (no-reply@famapp.in) exact
 * amountPaise + UTR, UTR deduped -> signed access code emailed ->
 * customer pastes code here -> signature + order/email/UTR/amount hashes
 * verified in-browser -> Plus/Pro unlocks for 30 days.
 * Android app subscriptions still go through Google Play Billing.
 * Free stays Free: 30 messages/month hard cap, no overage charge.
 */
(function () {
  "use strict";
  var PRICES = { plus: 299, pro: 699 };
  var NAMES = { plus: "Plus", pro: "Pro" };
  var PAY_UPI = "9047070597@fam";
  var VERIFY_EMAIL = "rishijayapriya@gmail.com";
  var ACCESS_PUBLIC_KEY = {"kty":"EC","x":"2wRwBYqXWAupOCKJ7bbvDg2D_TMaCGZK_yqX6TK31IA","y":"dBJ_gErbpG7gqvgSSNjBM3A_8uCvw5JHlXE1ulGW2Wc","crv":"P-256"};

  function validEmail(e) { return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(e || ""); }
  function $(id) { return document.getElementById(id); }
  function esc(s) {
    return String(s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }
  function loadOrders() {
    try {
      var o = JSON.parse(localStorage.getItem("rishu-payments") || "[]");
      return Array.isArray(o) ? o.filter(function (x) {
        return x && typeof x === "object" && x.orderId && PRICES[x.plan];
      }) : [];
    } catch (e) { return []; }
  }
  function saveOrders(o) {
    try { localStorage.setItem("rishu-payments", JSON.stringify(o.slice(0, 20))); } catch (e) {}
  }
  function pendingOrderText(x) {
    return "PAYVERIFY\nAPP: rishu\nORDER_ID: " + x.orderId + "\nITEM: Rishu " + NAMES[x.plan] +
      "\nAMOUNT_PAISE: " + x.amountPaise + "\nEMAIL: " + x.email + "\nUTR: " + x.utr;
  }
  function shaHex(x) {
    return crypto.subtle.digest("SHA-256", new TextEncoder().encode(String(x).trim().toLowerCase()))
      .then(function (b) {
        return Array.from(new Uint8Array(b)).map(function (v) {
          return v.toString(16).padStart(2, "0");
        }).join("");
      });
  }
  function b64uBytes(x) {
    x = x.replace(/-/g, "+").replace(/_/g, "/");
    while (x.length % 4) x += "=";
    return Uint8Array.from(atob(x), function (c) { return c.charCodeAt(0); });
  }

  function unlock(email, plan, method, expiryMs) {
    /* Never extend past the signed code's own expiry, and never grant
       more than 30 days from entry. */
    var cap = Date.now() + 30 * 864e5;
    var expiry = new Date(expiryMs ? Math.min(cap, expiryMs) : cap).toISOString();
    var ent = {
      plan: plan, effective_plan: plan, status: "active", period: "monthly",
      source: "famapp_email_verified", email: email.trim().toLowerCase(),
      method: method || "upi_famapp", expiry_time: expiry
    };
    try { localStorage.setItem("rishu-entitlement", JSON.stringify(ent)); } catch (e) {}
    window.dispatchEvent(new CustomEvent("rishu-entitlement", { detail: ent }));
    return ent;
  }
  function currentEnt() {
    try {
      var ent = JSON.parse(localStorage.getItem("rishu-entitlement") || "null");
      if (ent && PRICES[ent.plan] &&
          (ent.source === "famapp_email_verified" || ent.source === "demo_auto_payment") &&
          Date.now() < Date.parse(ent.expiry_time)) return ent;
    } catch (e) {}
    return null;
  }

  function renderStatus() {
    var box = $("autopayStatus"); if (!box) return;
    var ent = currentEnt();
    var pending = loadOrders().filter(function (x) { return x.status === "pending"; })[0];
    if (ent) {
      box.innerHTML = "✅ <strong>Rishu " + NAMES[ent.plan] + " active</strong> · " +
        esc(ent.email) + " · till " + new Date(ent.expiry_time).toLocaleDateString("en-IN") +
        ' <button type="button" class="link-btn" id="autopayReset">Back to Free</button>';
      var r = $("autopayReset");
      if (r) r.addEventListener("click", function () {
        try { localStorage.removeItem("rishu-entitlement"); } catch (e) {}
        window.dispatchEvent(new CustomEvent("rishu-entitlement", { detail: { plan: "free" } }));
        renderStatus();
      });
    } else if (pending) {
      box.innerHTML = "⏳ <strong>Pending Verification</strong> — Rishu " + NAMES[pending.plan] +
        " · ₹" + (pending.amountPaise / 100).toFixed(2) + " · Order " + esc(pending.orderId) +
        ". Email order record anuppina, FamApp exact amount + UTR match aana (~5 min check) access code email varum.<br>" +
        '<a class="btn primary small" href="mailto:' + VERIFY_EMAIL +
        "?subject=" + encodeURIComponent("PAYVERIFY " + pending.orderId) +
        "&body=" + encodeURIComponent(pendingOrderText(pending)) +
        '">📧 Email order record (required)</a> ' +
        '<a class="btn ghost small" target="_blank" rel="noopener" href="https://wa.me/919047070597?text=' +
        encodeURIComponent(pendingOrderText(pending)) + '">WhatsApp backup record</a>';
    } else {
      box.innerHTML = "Current: <strong>Free</strong> · 30 messages/month hard cap · no overage charge ever. " +
        "Exact unique amount pay panni UTR + email record anuppunga — FamApp verify aana Plus/Pro automatic-aa unlock aagum.";
    }
  }

  function init() {
    var payBtn = $("autopayPay"); if (!payBtn) return;
    renderStatus();
    function prefill(){var u=window.rishuUser;if(u&&u.email){if($("autopayEmail"))$("autopayEmail").value=u.email;if($("autopayCodeEmail"))$("autopayCodeEmail").value=u.email;}}
    prefill();document.addEventListener("rishu-login",prefill);

    function showOrder(order) {
      var out = $("autopayResult");
      var payable = (order.amountPaise / 100).toFixed(2);
      var intent = "upi://pay?pa=" + encodeURIComponent(PAY_UPI) +
        "&pn=" + encodeURIComponent("Rishu") + "&am=" + payable +
        "&cu=INR&tn=" + encodeURIComponent("Rishu " + NAMES[order.plan] + " " + order.orderId);
      var accountNote = (window.rishuUser && window.rishuUser.email &&
          window.rishuUser.email !== order.email)
        ? "<br>⚠️ Note: login email vera, payment email vera — access code payment email-ku dhaan pogum."
        : (!window.rishuUser || window.rishuUser.guest)
        ? "<br>👽 Account signup panna payment unga registered email-ku tied aagum (mela Account card)."
        : "";
      out.innerHTML =
        "💳 <strong>Rishu " + NAMES[order.plan] + "</strong> · Exact unique amount <strong>₹" + payable +
        "</strong> · Order " + esc(order.orderId) + "<br>UPI ID: <strong>" + PAY_UPI +
        "</strong> — amount maathadha, exact-aa pay pannunga." + accountNote + "<br>" +
        '<img id="autopayQr" alt="UPI QR ₹' + payable + '" width="220" height="220" referrerpolicy="no-referrer" ' +
        'style="background:#fff;border-radius:16px;margin:10px 0;max-width:100%;height:auto" ' +
        'src="https://api.qrserver.com/v1/create-qr-code/?size=220x220&data=' +
        encodeURIComponent(intent) + '"><br>' +
        '<span id="autopayQrNote"></span>' +
        '<a class="btn primary small" href="' + intent + '">Pay ₹' + payable + ' in UPI app</a> ' +
        '<button type="button" class="btn ghost small" id="autopayCopyUpi">📋 Copy UPI ID</button>' +
        '<label style="display:block;margin-top:12px">UTR / transaction ID (12-digit)' +
        '<input id="autopayUtr" inputmode="numeric" autocomplete="off" maxlength="12" placeholder="12-digit UTR"></label>' +
        '<button type="button" class="btn primary small" id="autopaySubmitUtr" style="margin-top:8px">' +
        "✅ Paid — UTR submit, verify pannunga</button>" +
        '<p class="muted small" id="autopayUtrMsg" role="status" aria-live="polite">⏳ UTR submit panna Pending Verification dhaan — access innum unlock aagaadhu.</p>' +
        '<button type="button" class="btn ghost small" id="autopayCancelOrder">Indha order cancel pannu</button>';
      var qr = $("autopayQr");
      if (qr) qr.addEventListener("error", function () {
        qr.style.display = "none";
        var n = $("autopayQrNote");
        if (n) n.innerHTML = "QR load aagala — UPI app button illa UPI ID " + PAY_UPI +
          " use panni exact ₹" + payable + " pay pannunga.<br>";
      });
      var cp = $("autopayCopyUpi");
      if (cp) cp.addEventListener("click", function () {
        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(PAY_UPI).then(function () {
            cp.textContent = "✅ Copied";
          }).catch(function () { cp.textContent = PAY_UPI; });
        } else { cp.textContent = PAY_UPI; }
      });
      var cancelBtn = $("autopayCancelOrder");
      if (cancelBtn) cancelBtn.addEventListener("click", function () {
        saveOrders(loadOrders().filter(function (x) { return x.orderId !== order.orderId; }));
        out.innerHTML = "Order cancel aayiduchu. Pay pannalana charge edhuvum illa.";
        renderStatus();
      });
      $("autopaySubmitUtr").addEventListener("click", function () {
        var utr = ($("autopayUtr").value || "").replace(/[\s-]/g, "");
        var note = $("autopayUtrMsg");
        if (!/^[0-9]{12}$/.test(utr)) {
          note.textContent = "⚠️ Correct 12-digit UTR enter pannunga.";
          return;
        }
        var orders = loadOrders();
        if (orders.some(function (x) {
          return x.utr === utr && x.orderId !== order.orderId &&
            (x.status === "approved" || x.status === "pending");
        })) {
          note.textContent = "⚠️ Indha UTR already use aayiduchu.";
          return;
        }
        var saved = orders.find(function (x) { return x.orderId === order.orderId; });
        if (saved) { saved.utr = utr; saved.status = "pending"; order = saved; }
        else { order.utr = utr; order.status = "pending"; orders.unshift(order); }
        saveOrders(orders);
        out.innerHTML =
          '<style>@keyframes pvspin{to{transform:rotate(360deg)}}.pv-spin{width:44px;height:44px;margin:6px auto;border-radius:50%;border:5px solid #0003;border-top-color:#7c5cff;animation:pvspin .9s linear infinite}@media(prefers-reduced-motion:reduce){.pv-spin{animation:none}}</style><div class="pv-spin" aria-hidden="true"></div>' +
          "<h3 style='margin:8px 0;text-align:center'>Wait few minutes, we are verifying your payment</h3>" +
          "⏳ <strong>Pending Verification</strong> — Plus/Pro innum unlock aagala.<br>" +
          "1) <strong>Email order record (required)</strong> tap panni send pannunga.<br>" +
          "2) FamApp alert-la ₹" + payable +
          " + UTR exact match aana access code <strong>" + esc(order.email) + "</strong>-ku email varum (~5 min-ku oru check, inbox/spam paarunga).<br>" +
          "3) Code vandha keezha box-la paste pannunga — appove unlock.<br>" +
          '<a class="btn primary small" href="mailto:' + VERIFY_EMAIL +
          "?subject=" + encodeURIComponent("PAYVERIFY " + order.orderId) +
          "&body=" + encodeURIComponent(pendingOrderText(order)) +
          '">📧 Email order record (required)</a> ' +
          '<a class="btn ghost small" target="_blank" rel="noopener" href="https://wa.me/919047070597?text=' +
          encodeURIComponent(pendingOrderText(order)) + '">WhatsApp backup record</a>' +
          '<p class="muted small">Code vandha keezha irukra box-la email + code paste panni unlock pannunga.</p>';
        renderStatus();
      });
    }

    payBtn.addEventListener("click", function () {
      var email = ($("autopayEmail").value || "").trim().toLowerCase();
      var plan = $("autopayPlan").value;
      var out = $("autopayResult");
      if (!PRICES[plan]) plan = "plus";
      if (!validEmail(email)) {
        out.innerHTML = "⚠️ Registered email ID correct-aa podunga — access code andha mail-ku dhaan pogum.";
        return;
      }
      var orders = loadOrders();
      /* Reuse a fresh unpaid order for the same email+plan so repeated
         taps (or a reload) never create confusing different amounts. */
      var order = orders.find(function (x) {
        return x.status === "created" && x.email === email && x.plan === plan &&
          Date.now() - (x.at || 0) < 2 * 3600e3;
      });
      if (!order) {
        order = {
          orderId: "RS-" + Date.now().toString(36).toUpperCase() + "-" +
            Math.floor(1000 + Math.random() * 9000),
          plan: plan,
          amountPaise: PRICES[plan] * 100 + 1 + Math.floor(Math.random() * 99),
          email: email, status: "created", at: Date.now()
        };
        orders.unshift(order);
        saveOrders(orders); /* persisted before payment: reload-safe */
      }
      showOrder(order);
    });

    /* Resume an unpaid order after reload so UTR entry is never lost. */
    var resume = loadOrders().find(function (x) {
      return x.status === "created" && Date.now() - (x.at || 0) < 24 * 3600e3;
    });
    if (resume && !currentEnt()) {
      if ($("autopayEmail") && !$("autopayEmail").value) $("autopayEmail").value = resume.email;
      if ($("autopayPlan")) $("autopayPlan").value = resume.plan;
      showOrder(resume);
    }

    var unlockBtn = $("autopayUnlock");
    if (unlockBtn) unlockBtn.addEventListener("click", function () {
      var email = ($("autopayCodeEmail").value || "").trim().toLowerCase();
      var code = ($("autopayCode").value || "").replace(/\s+/g, "");
      var out = $("autopayCodeResult");
      (async function () {
        try {
          var parts = code.split(".");
          if (parts.length !== 2) throw 0;
          var key = await crypto.subtle.importKey("jwk", ACCESS_PUBLIC_KEY,
            { name: "ECDSA", namedCurve: "P-256" }, false, ["verify"]);
          var ok = await crypto.subtle.verify({ name: "ECDSA", hash: "SHA-256" }, key,
            b64uBytes(parts[1]), new TextEncoder().encode(parts[0]));
          if (!ok) throw 0;
          var payload = JSON.parse(new TextDecoder().decode(b64uBytes(parts[0])));
          if (payload.app !== "rishu" || !PRICES[payload.plan] ||
              !(payload.exp * 1000 > Date.now())) throw 0;
          var orders = loadOrders();
          var x = orders.find(function (y) {
            return y.orderId === payload.orderId && y.status === "pending";
          });
          if (!x || payload.plan !== x.plan ||
              payload.amountPaise !== x.amountPaise || x.email !== email ||
              payload.emailHash !== await shaHex(x.email) ||
              payload.utrHash !== await shaHex(x.utr)) throw 0;
          if (orders.some(function (y) { return y.utr === x.utr && y.status === "approved"; })) throw 0;
          x.status = "approved"; saveOrders(orders);
          unlock(email, x.plan, "access_code", payload.exp * 1000);
          out.innerHTML = "✅ <strong>Rishu " + NAMES[x.plan] +
            " unlock aayiduchu!</strong> FamApp payment verified.";
          renderStatus();
        } catch (e) {
          out.innerHTML = "⚠️ Invalid / mismatched access code. Payment panna email + emailed code exact-aa podunga.";
        }
      })();
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else { init(); }

  window.RishuAutoPay = { unlock: unlock, pendingOrderText: pendingOrderText };
})();
