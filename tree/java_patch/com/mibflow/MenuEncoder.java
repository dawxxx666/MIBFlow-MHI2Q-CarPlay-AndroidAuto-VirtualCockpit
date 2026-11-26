package com.mibflow;

import com.luka.carplay.framework.Log;

import org.dsi.ifc.base.DSIListener;
import org.dsi.ifc.keypanel.DSIKeyPanel;

/** Raw left-roller rotation for the Quick Menu (DSIKeyPanel ATTR_ENCODER2 = 23). */
public final class MenuEncoder {
    private static final int ATTR_ENCODER2 = 23;

    private MenuEncoder() { }

    public static void notifications(DSIKeyPanel panel, DSIListener listener, boolean on) {
        try {
            if (on) panel.setNotification(ATTR_ENCODER2, listener);
            else panel.clearNotification(ATTR_ENCODER2, listener);
        } catch (Throwable t) {
            try { Log.w("MIBFlowEncoder", "encoder notification unavailable; stock map-scale input retained"); }
            catch (Throwable ignored) { }
        }
    }

    public static void raw(int keyboardId, int keyCode, int steps, int subSteps, int validFlag) {
        if (validFlag != 1 || (keyboardId != 4 && keyboardId != 8) || keyCode != 40
                || steps == 0 || steps < -128 || steps > 127) return;
        QuickMenu.onEncoder(steps, 1);
    }
}
