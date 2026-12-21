package com.rishijaishankarjayapriya.rishu;

import com.android.billingclient.api.AcknowledgePurchaseParams;
import com.android.billingclient.api.BillingClient;
import com.android.billingclient.api.BillingClientStateListener;
import com.android.billingclient.api.BillingFlowParams;
import com.android.billingclient.api.BillingResult;
import com.android.billingclient.api.PendingPurchasesParams;
import com.android.billingclient.api.ProductDetails;
import com.android.billingclient.api.Purchase;
import com.android.billingclient.api.PurchasesUpdatedListener;
import com.android.billingclient.api.QueryProductDetailsParams;
import com.android.billingclient.api.QueryPurchasesParams;
import com.getcapacitor.JSArray;
import com.getcapacitor.JSObject;
import com.getcapacitor.Plugin;
import com.getcapacitor.PluginCall;
import com.getcapacitor.PluginMethod;
import com.getcapacitor.annotation.CapacitorPlugin;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * Real Google Play Billing (Library 9.x) bridge for the Rishu web layer.
 *
 * Products (Play Console, see docs/SUBSCRIPTIONS.md):
 *   rishu_plus  base plans monthly / yearly
 *   rishu_pro   base plans monthly / yearly
 *
 * This plugin only starts Play's own purchase sheet and reports the
 * resulting purchase tokens. Entitlement unlock happens after the
 * backend verifies the token with the Play Developer API
 * (rishu/billing.py); acknowledgement is done server-side, with
 * {@link #acknowledge} here as the on-device fallback.
 */
@CapacitorPlugin(name = "RishuBilling")
public class RishuBillingPlugin extends Plugin implements PurchasesUpdatedListener {

    private static final String[] PRODUCT_IDS = {"rishu_plus", "rishu_pro"};

    private BillingClient billingClient;
    private final Map<String, ProductDetails> productDetails = new HashMap<>();
    private boolean connecting = false;

    @Override
    public void load() {
        billingClient = BillingClient.newBuilder(getContext())
                .setListener(this)
                .enablePendingPurchases(PendingPurchasesParams.newBuilder()
                        .enableOneTimeProducts()
                        .enablePrepaidPlans()
                        .build())
                .build();
        connect(null);
    }

    private void connect(Runnable onReady) {
        if (billingClient.isReady()) {
            if (onReady != null) onReady.run();
            return;
        }
        if (connecting) return;
        connecting = true;
        billingClient.startConnection(new BillingClientStateListener() {
            @Override
            public void onBillingSetupFinished(BillingResult result) {
                connecting = false;
                if (result.getResponseCode() == BillingClient.BillingResponseCode.OK
                        && onReady != null) {
                    onReady.run();
                }
            }

            @Override
            public void onBillingServiceDisconnected() {
                connecting = false;
                // Play will reconnect on the next call via connect().
            }
        });
    }

    private JSObject purchaseToJson(Purchase purchase) {
        JSObject obj = new JSObject();
        JSArray products = new JSArray();
        for (String product : purchase.getProducts()) products.put(product);
        obj.put("products", products);
        obj.put("purchaseToken", purchase.getPurchaseToken());
        obj.put("orderId", purchase.getOrderId());
        obj.put("purchaseState", purchase.getPurchaseState());
        obj.put("acknowledged", purchase.isAcknowledged());
        obj.put("autoRenewing", purchase.isAutoRenewing());
        obj.put("purchaseTime", purchase.getPurchaseTime());
        return obj;
    }

    @Override
    public void onPurchasesUpdated(BillingResult result, List<Purchase> purchases) {
        JSObject event = new JSObject();
        event.put("responseCode", result.getResponseCode());
        event.put("debugMessage", result.getDebugMessage());
        JSArray array = new JSArray();
        if (purchases != null) {
            for (Purchase purchase : purchases) array.put(purchaseToJson(purchase));
        }
        event.put("purchases", array);
        notifyListeners("purchaseUpdated", event);
    }

    /** Query Play for product details + localized prices/offers. */
    @PluginMethod
    public void getProducts(PluginCall call) {
        connect(() -> {
            List<QueryProductDetailsParams.Product> products = new ArrayList<>();
            for (String id : PRODUCT_IDS) {
                products.add(QueryProductDetailsParams.Product.newBuilder()
                        .setProductId(id)
                        .setProductType(BillingClient.ProductType.SUBS)
                        .build());
            }
            QueryProductDetailsParams params = QueryProductDetailsParams.newBuilder()
                    .setProductList(products)
                    .build();
            billingClient.queryProductDetailsAsync(params, (result, queryResult) -> {
                if (result.getResponseCode() != BillingClient.BillingResponseCode.OK) {
                    call.reject("Play product query failed: "
                            + result.getDebugMessage(), String.valueOf(result.getResponseCode()));
                    return;
                }
                JSArray array = new JSArray();
                for (ProductDetails details : queryResult.getProductDetailsList()) {
                    productDetails.put(details.getProductId(), details);
                    JSObject product = new JSObject();
                    product.put("productId", details.getProductId());
                    product.put("title", details.getTitle());
                    product.put("description", details.getDescription());
                    JSArray offers = new JSArray();
                    List<ProductDetails.SubscriptionOfferDetails> offerList =
                            details.getSubscriptionOfferDetails();
                    if (offerList != null) {
                        for (ProductDetails.SubscriptionOfferDetails offer : offerList) {
                            JSObject offerJson = new JSObject();
                            offerJson.put("basePlanId", offer.getBasePlanId());
                            offerJson.put("offerId", offer.getOfferId());
                            offerJson.put("offerToken", offer.getOfferToken());
                            JSArray phases = new JSArray();
                            for (ProductDetails.PricingPhase phase
                                    : offer.getPricingPhases().getPricingPhaseList()) {
                                JSObject phaseJson = new JSObject();
                                phaseJson.put("formattedPrice", phase.getFormattedPrice());
                                phaseJson.put("priceCurrencyCode", phase.getPriceCurrencyCode());
                                phaseJson.put("billingPeriod", phase.getBillingPeriod());
                                phaseJson.put("billingCycleCount", phase.getBillingCycleCount());
                                phaseJson.put("recurrenceMode", phase.getRecurrenceMode());
                                phases.put(phaseJson);
                            }
                            offerJson.put("pricingPhases", phases);
                            offers.put(offerJson);
                        }
                    }
                    product.put("offers", offers);
                    array.put(product);
                }
                JSObject ret = new JSObject();
                ret.put("products", array);
                call.resolve(ret);
            });
        });
    }

    /**
     * Launch Play's purchase sheet for productId + basePlanId.
     * Result arrives via the "purchaseUpdated" listener event.
     */
    @PluginMethod
    public void purchase(PluginCall call) {
        String productId = call.getString("productId");
        String basePlanId = call.getString("basePlanId", "monthly");
        String offerId = call.getString("offerId");
        String obfuscatedAccountId = call.getString("obfuscatedAccountId");
        if (productId == null) {
            call.reject("productId is required");
            return;
        }
        connect(() -> {
            ProductDetails details = productDetails.get(productId);
            if (details == null) {
                call.reject("Product not loaded; call getProducts first");
                return;
            }
            String offerToken = null;
            List<ProductDetails.SubscriptionOfferDetails> offers =
                    details.getSubscriptionOfferDetails();
            if (offers != null) {
                for (ProductDetails.SubscriptionOfferDetails offer : offers) {
                    boolean baseMatches = basePlanId.equals(offer.getBasePlanId());
                    boolean offerMatches = offerId == null
                            ? offer.getOfferId() == null
                            : offerId.equals(offer.getOfferId());
                    if (baseMatches && offerMatches) {
                        offerToken = offer.getOfferToken();
                        break;
                    }
                }
            }
            if (offerToken == null) {
                call.reject("No Play offer for " + productId + "/" + basePlanId);
                return;
            }
            BillingFlowParams.ProductDetailsParams productParams =
                    BillingFlowParams.ProductDetailsParams.newBuilder()
                            .setProductDetails(details)
                            .setOfferToken(offerToken)
                            .build();
            BillingFlowParams.Builder flowBuilder = BillingFlowParams.newBuilder()
                    .setProductDetailsParamsList(List.of(productParams));
            if (obfuscatedAccountId != null && !obfuscatedAccountId.isEmpty()) {
                flowBuilder.setObfuscatedAccountId(obfuscatedAccountId);
            }
            BillingResult result = billingClient.launchBillingFlow(
                    getActivity(), flowBuilder.build());
            if (result.getResponseCode() != BillingClient.BillingResponseCode.OK) {
                call.reject("Could not launch Play billing: "
                        + result.getDebugMessage(), String.valueOf(result.getResponseCode()));
                return;
            }
            JSObject ret = new JSObject();
            ret.put("launched", true);
            call.resolve(ret);
        });
    }

    /** Owned subscriptions on this Play account (Restore Purchases). */
    @PluginMethod
    public void queryPurchases(PluginCall call) {
        connect(() -> {
            QueryPurchasesParams params = QueryPurchasesParams.newBuilder()
                    .setProductType(BillingClient.ProductType.SUBS)
                    .build();
            billingClient.queryPurchasesAsync(params, (result, purchases) -> {
                if (result.getResponseCode() != BillingClient.BillingResponseCode.OK) {
                    call.reject("Play purchase query failed: "
                            + result.getDebugMessage(), String.valueOf(result.getResponseCode()));
                    return;
                }
                JSArray array = new JSArray();
                for (Purchase purchase : purchases) array.put(purchaseToJson(purchase));
                JSObject ret = new JSObject();
                ret.put("purchases", array);
                call.resolve(ret);
            });
        });
    }

    /** On-device acknowledgement fallback (server ack is primary). */
    @PluginMethod
    public void acknowledge(PluginCall call) {
        String token = call.getString("purchaseToken");
        if (token == null || token.isEmpty()) {
            call.reject("purchaseToken is required");
            return;
        }
        connect(() -> {
            AcknowledgePurchaseParams params = AcknowledgePurchaseParams.newBuilder()
                    .setPurchaseToken(token)
                    .build();
            billingClient.acknowledgePurchase(params, result -> {
                if (result.getResponseCode() == BillingClient.BillingResponseCode.OK) {
                    JSObject ret = new JSObject();
                    ret.put("acknowledged", true);
                    call.resolve(ret);
                } else {
                    call.reject("Acknowledge failed: " + result.getDebugMessage(),
                            String.valueOf(result.getResponseCode()));
                }
            });
        });
    }
}
