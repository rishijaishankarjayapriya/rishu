/* Rishu auto payment confirmation -> access (Plus / Pro).
 *
 * DEMO flow on web: no real charge. Pay (demo) -> payment confirmed ->
 * access code auto-generated, tied to the customer's registered email ->
 * code receipt by email/WhatsApp options -> Plus/Pro auto-unlocks on this
 * device; the same email + code unlocks on any other device worldwide.
 *
 * REAL flow (Android + backend): Google Play Billing purchase ->
 * server verifies purchase token (subscriptionsv2.get) + RTDN webhook ->
 * entitlement auto-activated -> confirmation email/WhatsApp with access
 * code -> app unlocks automatically, even while the owner sleeps.
 * Web worldwide alternative: Razorpay (India UPI/GPay/FamPay) / Stripe
 * (worldwide cards) webhook -> same auto-activation. See
 * docs/AUTO_PAYMENT_ACCESS.md. Free stays Free: 30 messages/month hard
 * cap, no overage charge, until a confirmed payment activates Plus/Pro.
 */
(function () {
  "use strict";
  var PRICES = { plus: 299, pro: 699 };
  var NAMES = { plus: "Plus", pro: "Pro" };

  function hash(str) {
    var h1 = 0xdeadbeef, h2 = 0x41c6ce57;
    for (var i = 0; i < str.length; i++) {
      var ch = str.charCodeAt(i);
      h1 = Math.imul(h1 ^ ch, 2654435761);
      h2 = Math.imul(h2 ^ ch, 1597334677);
    }
    h1 = Math.imul(h1 ^ (h1 >>> 16), 2246822507) ^ Math.imul(h2 ^ (h2 >>> 13), 3266489909);
    h2 = Math.imul(h2 ^ (h2 >>> 16), 2246822507) ^ Math.imul(h1 ^ (h1 >>> 13), 3266489909);
    return (h2 >>> 0).toString(36).toUpperCase() + (h1 >>> 0).toString(36).toUpperCase();
  }
  function accessCode(email, plan) {
    var h = hash("rishu-access|" + email.trim().toLowerCase() + "|" + plan);
    return "RISHU-" + plan.toUpperCase() + "-" + h.slice(0, 6) + "-" + h.slice(6, 12);
  }
  function validEmail(e) { return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(e || ""); }
  function $(id) { return document.getElementById(id); }
  function esc(s) {
    return String(s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }

  function unlock(email, plan, method) {
    var expiry = new Date(Date.now() + 30 * 864e5).toISOString();
    var ent = {
      plan: plan, effective_plan: plan, status: "active", period: "monthly",
      source: "demo_auto_payment", email: email.trim().toLowerCase(),
      method: method || "demo", expiry_time: expiry
    };
    try { localStorage.setItem("rishu-entitlement", JSON.stringify(ent)); } catch (e) {}
    window.dispatchEvent(new CustomEvent("rishu-entitlement", { detail: ent }));
    return ent;
  }
  function currentDemo() {
    try {
      var ent = JSON.parse(localStorage.getItem("rishu-entitlement") || "null");
      if (ent && ent.source === "demo_auto_payment" &&
          Date.now() < Date.parse(ent.expiry_time)) return ent;
    } catch (e) {}
    return null;
  }

  function renderStatus() {
    var box = $("autopayStatus"); if (!box) return;
    var ent = currentDemo();
    if (ent) {
      box.innerHTML = "✅ <strong>Rishu " + NAMES[ent.plan] + " active (demo)</strong> · " +
        esc(ent.email) + " · till " + new Date(ent.expiry_time).toLocaleDateString("en-IN") +
        ' <button type="button" class="link-btn" id="autopayReset">Back to Free</button>';
      var r = $("autopayReset");
      if (r) r.addEventListener("click", function () {
        try { localStorage.removeItem("rishu-entitlement"); } catch (e) {}
        window.dispatchEvent(new CustomEvent("rishu-entitlement", { detail: { plan: "free" } }));
        renderStatus();
      });
    } else {
      box.innerHTML = "Current: <strong>Free</strong> · 30 messages/month hard cap · no overage charge ever. " +
        "Payment confirm aana Plus/Pro automatic-aa unlock aagum.";
    }
  }

  function init() {
    var payBtn = $("autopayPay"); if (!payBtn) return;
    renderStatus();

    payBtn.addEventListener("click", function () {
      var email = ($("autopayEmail").value || "").trim();
      var plan = $("autopayPlan").value;
      var method = $("autopayMethod").value;
      var out = $("autopayResult");
      if (!validEmail(email)) {
        out.innerHTML = "⚠️ Registered email ID correct-aa podunga — code andha mail-ku dhaan pogum.";
        return;
      }
      payBtn.disabled = true;
      out.innerHTML = "⏳ Payment processing… (" + esc(method) + " demo)";
      setTimeout(function () {
        var code = accessCode(email, plan);
        var ent = unlock(email, plan, method);
        var msg = "Vanakkam! Rishu " + NAMES[plan] + " payment confirmed ✅\n" +
          "Amount: ₹" + PRICES[plan] + "/month (demo)\n" +
          "Registered email: " + email + "\nAccess code: " + code + "\n" +
          "Indha code-a Rishu app Plans page-la potta Plus/Pro access automatic-aa unlock aagum. " +
          "Valid till " + new Date(ent.expiry_time).toLocaleDateString("en-IN") + ".";
        out.innerHTML =
          "✅ <strong>Payment confirmed — Rishu " + NAMES[plan] + " automatic-aa unlock aayiduchu!</strong><br>" +
          "Access code (registered email-ku tied): <strong>" + code + "</strong><br>" +
          '<a class="btn ghost small" href="mailto:' + encodeURIComponent(email) +
          "?subject=" + encodeURIComponent("Rishu " + NAMES[plan] + " access code") +
          "&body=" + encodeURIComponent(msg) + '">📧 Code email pannu</a> ' +
          '<a class="btn ghost small" target="_blank" rel="noopener" href="https://wa.me/?text=' +
          encodeURIComponent(msg) + '">📲 Code WhatsApp pannu</a> ' +
          '<button type="button" class="btn ghost small" id="autopayCopy">📋 Code copy</button>';
        var cp = $("autopayCopy");
        if (cp) cp.addEventListener("click", function () {
          if (navigator.clipboard) navigator.clipboard.writeText(code);
          cp.textContent = "✅ Copied";
        });
        payBtn.disabled = false;
        renderStatus();
      }, 900);
    });

    var unlockBtn = $("autopayUnlock");
    if (unlockBtn) unlockBtn.addEventListener("click", function () {
      var email = ($("autopayCodeEmail").value || "").trim();
      var code = ($("autopayCode").value || "").trim().toUpperCase();
      var out = $("autopayCodeResult");
      var plan = code.indexOf("RISHU-PRO-") === 0 ? "pro"
        : code.indexOf("RISHU-PLUS-") === 0 ? "plus" : null;
      if (!validEmail(email) || !plan || code !== accessCode(email, plan)) {
        out.innerHTML = "⚠️ Email / code match aagala. Payment confirm aana registered email + code exact-aa podunga.";
        return;
      }
      unlock(email, plan, "access_code");
      out.innerHTML = "✅ <strong>Rishu " + NAMES[plan] + " unlock aayiduchu!</strong> Worldwide endha device-layum indha email + code work aagum.";
      renderStatus();
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else { init(); }

  window.RishuAutoPay = { accessCode: accessCode, unlock: unlock };
})();
