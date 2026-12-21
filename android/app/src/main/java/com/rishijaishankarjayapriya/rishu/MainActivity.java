package com.rishijaishankarjayapriya.rishu;

import android.os.Bundle;
import com.getcapacitor.BridgeActivity;

public class MainActivity extends BridgeActivity {
    @Override
    public void onCreate(Bundle savedInstanceState) {
        registerPlugin(RishuBillingPlugin.class);
        super.onCreate(savedInstanceState);
    }
}
