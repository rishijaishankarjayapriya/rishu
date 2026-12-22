/* Rishu Play Billing bridge.
 *
 * Android (Capacitor): real Google Play Billing via the native
 * RishuBilling plugin (products rishu_plus / rishu_pro, base plans
 * monthly / yearly). Purchase tokens are sent to the owner's backend
 * (/billing/verify) for server verification + acknowledgement when a
 * backend URL is set; entitlement then comes from Google's answer.
 * Without a backend the purchase is acknowledged on-device and marked
 * "verification pending" until the backend confirms it.
 *
 * Web/PWA: Play Billing is preview only here; Plus/Pro unlock through
 * the UPI + FamApp email-verification flow in autopay.js (signed access
 * code). No demo upgrade, no fake success anywhere.
 */
(function () {
  "use strict";
  var PRODUCTS = { plus: "rishu_plus", pro: "rishu_pro" };
  var ENTITLEMENT_KEY = "rishu-entitlement";
  var plugin = null;
  var productsCache = null;
  var pendingPurchase = null;

  function isNative() {
    return !!(window.Capacitor && window.Capacitor.isNativePlatform &&
      window.Capacitor.isNativePlatform() &&
      window.Capacitor.Plugins && window.Capacitor.Plugins.RishuBilling);
  }
  function nativePlugin() {
    if (!plugin && isNative()) plugin = window.Capacitor.Plugins.RishuBilling;
    return plugin;
  }
  function backendUrl() {
    try {
      return (localStorage.getItem("rishu-backend-url") || "").replace(/\/$/, "");
    } catch (e) { return ""; }
  }
  function entitlement() {
    try {
      var raw = localStorage.getItem(ENTITLEMENT_KEY);
      if (raw) {
        var ent = JSON.parse(raw);
        if (ent && typeof ent === "object" && !Array.isArray(ent)) return ent;
      }
    } catch (e) {}
    return { plan: "free", effective_plan: "free", status: "active",
             period: "monthly", source: "free" };
  }
  function isFamappActive(ent) {
    return ent && ent.source === "famapp_email_verified" &&
      (ent.plan === "plus" || ent.plan === "pro") &&
      Date.now() < Date.parse(ent.expiry_time);
  }
  function saveEntitlement(ent) {
    try { localStorage.setItem(ENTITLEMENT_KEY, JSON.stringify(ent)); }
    catch (e) {}
    window.dispatchEvent(new CustomEvent("rishu-entitlement",
      { detail: ent }));
    return ent;
  }
  function effectivePlan() {
    var ent = entitlement();
    if (ent.status === "hold" || ent.status === "expired") return "free";
    if (ent.expiry_time && ent.status !== "grace" &&
        !(Date.now() < Date.parse(ent.expiry_time))) return "free";
    var plan = ent.effective_plan || ent.plan || "free";
    return (plan === "plus" || plan === "pro") ? plan : "free";
  }

  function recurringPrice(offer) {
    var phases = (offer && offer.pricingPhases) || [];
    for (var i = phases.length - 1; i >= 0; i--) {
      if (!phases[i].billingCycleCount) return phases[i].formattedPrice;
    }
    return phases.length ? phases[phases.length - 1].formattedPrice : null;
  }

  async function getProducts() {
    if (!isNative()) return { state: "preview", products: [] };
    if (productsCache) return productsCache;
    var result = await nativePlugin().getProducts();
    productsCache = { state: "ready", products: result.products || [] };
    return productsCache;
  }

  function priceFor(plan, period) {
    if (!productsCache) return null;
    var product = productsCache.products.find(function (p) {
      return p.productId === PRODUCTS[plan];
    });
    if (!product) return null;
    var offer = (product.offers || []).find(function (o) {
      return o.basePlanId === period && !o.offerId;
    }) || (product.offers || []).find(function (o) {
      return o.basePlanId === period;
    });
    return offer ? recurringPrice(offer) : null;
  }

  async function verifyOnBackend(purchaseToken) {
    var base = backendUrl();
    if (!base) return null;
    var resp = await fetch(base + "/billing/verify", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ user_id: "default",
                             purchase_token: purchaseToken })
    });
    if (!resp.ok) {
      var detail = "";
      try { detail = (await resp.json()).detail || ""; } catch (e) {}
      throw new Error(detail || ("backend " + resp.status));
    }
    return resp.json();
  }

  async function applyPurchase(purchase, plan, period) {
    /* purchaseState: 1 = purchased, 2 = pending (e.g. cash/UPI pending) */
    if (purchase.purchaseState === 2) {
      return { state: "pending",
               message: "Payment pending — Play confirm panna apram unlock aagum." };
    }
    if (purchase.purchaseState !== 1) {
      return { state: "error", message: "Purchase complete aagala." };
    }
    if (backendUrl()) {
      var verified = await verifyOnBackend(purchase.purchaseToken);
      saveEntitlement(verified);
      return { state: "verified", entitlement: verified };
    }
    if (!purchase.acknowledged) {
      await nativePlugin().acknowledge(
        { purchaseToken: purchase.purchaseToken });
    }
    var ent = saveEntitlement({
      plan: plan, effective_plan: plan, status: "active", period: period,
      product_id: PRODUCTS[plan], base_plan_id: period,
      acknowledged: true, source: "play_client_verification_pending"
    });
    return { state: "purchased_unverified", entitlement: ent,
             message: "Play purchase mudinjiduchu. Backend set panna " +
                      "server verification-um mudiyum." };
  }

  async function purchase(plan, period) {
    if (!isNative()) {
      return { state: "preview",
               message: "Web-la purchase panna mudiyadhu. Android app-la " +
                        "Google Play vazhiya subscribe pannunga." };
    }
    var productId = PRODUCTS[plan];
    if (!productId) return { state: "error", message: "Unknown plan." };
    await getProducts();
    return new Promise(function (resolve) {
      pendingPurchase = { plan: plan, period: period, resolve: resolve };
      nativePlugin().purchase({ productId: productId, basePlanId: period })
        .catch(function (err) {
          pendingPurchase = null;
          resolve({ state: "error",
                    message: String(err && err.message || err) });
        });
    });
  }

  function onPurchaseUpdated(event) {
    if (!pendingPurchase) return;
    var pending = pendingPurchase;
    pendingPurchase = null;
    if (event.responseCode === 1) { /* USER_CANCELED */
      pending.resolve({ state: "cancelled",
                        message: "Purchase cancel panniteenga. Charge illa." });
      return;
    }
    var purchases = event.purchases || [];
    if (event.responseCode !== 0 || !purchases.length) {
      pending.resolve({ state: "error",
        message: event.debugMessage || "Play billing error." });
      return;
    }
    applyPurchase(purchases[0], pending.plan, pending.period)
      .then(pending.resolve)
      .catch(function (err) {
        pending.resolve({ state: "verification_failed",
          message: "Purchase Play-la mudinjiduchu, aana server " +
                   "verification fail: " + String(err && err.message || err) +
                   ". Restore purchases try pannunga." });
      });
  }

  async function restore() {
    if (!isNative()) {
      return { state: "preview",
               message: "Restore Android app-la dhaan mudiyum." };
    }
    var result = await nativePlugin().queryPurchases();
    var purchases = (result.purchases || []).filter(function (p) {
      return p.purchaseState === 1;
    });
    if (!purchases.length) {
      if (!isFamappActive(entitlement())) {
        saveEntitlement({ plan: "free", effective_plan: "free",
                          status: "active", period: "monthly",
                          source: "free" });
      }
      return { state: "none",
               message: "Indha Play account-la subscription edhuvum illa." };
    }
    var base = backendUrl();
    if (base) {
      var resp = await fetch(base + "/billing/restore", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          user_id: "default",
          purchase_tokens: purchases.map(function (p) {
            return p.purchaseToken;
          })
        })
      });
      if (!resp.ok) throw new Error("backend " + resp.status);
      var ent = saveEntitlement(await resp.json());
      return { state: "verified", entitlement: ent };
    }
    var first = purchases[0];
    var plan = first.products.indexOf(PRODUCTS.pro) >= 0 ? "pro" : "plus";
    return applyPurchase(first, plan, "monthly");
  }

  async function refreshEntitlement() {
    var base = backendUrl();
    if (base) {
      try {
        var resp = await fetch(base + "/billing/entitlement?user_id=default");
        if (resp.ok) {
          var fresh = await resp.json();
          var freshPlan = fresh && (fresh.effective_plan || fresh.plan);
          if (freshPlan !== "plus" && freshPlan !== "pro" &&
              isFamappActive(entitlement())) return entitlement();
          return saveEntitlement(fresh);
        }
      } catch (e) { /* offline: keep last known entitlement */ }
    }
    if (isNative()) {
      try { await restore(); } catch (e) {}
    }
    return entitlement();
  }

  if (isNative()) {
    nativePlugin().addListener("purchaseUpdated", onPurchaseUpdated);
  }

  window.RishuBilling = {
    PRODUCTS: PRODUCTS,
    isNative: isNative,
    entitlement: entitlement,
    effectivePlan: effectivePlan,
    getProducts: getProducts,
    priceFor: priceFor,
    purchase: purchase,
    restore: restore,
    refreshEntitlement: refreshEntitlement
  };
})();
