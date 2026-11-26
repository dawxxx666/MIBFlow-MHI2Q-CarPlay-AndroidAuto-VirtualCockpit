/*
 * MIBFlow: "is the Virtual Cockpit showing its map tab?" for roller gestures
 * (long press = Quick Menu / Phone<->Audi, short press = route-info toggle).
 * Evidence, best first: the VC's confirmed main context (20 = navigation map)
 * when IMMICombiScreenChangeManager exists; otherwise the last BAP
 * lvdsMapIsVisible report and stock leave-map context requests.
 */
package com.mibflow;

import com.luka.carplay.core.AltScreenModule;
import com.luka.carplay.framework.Log;

import de.audi.atip.mmicombi.IMMICombiScreenChangeManager;
import de.audi.atip.mmicombi.exchange.MMICombiDisplayStatus;
import de.audi.tghu.navi.app.cluster.AltScreenCombiBAPListener;

public final class InputSurface {
    private static final Object LOCK = new Object();
    private static boolean known;
    private static boolean map;
    private static String source = "none";
    private static volatile AltScreenCombiBAPListener bap;
    private static volatile Object combiManager;

    private InputSurface() { }

    public static void bindBap(AltScreenCombiBAPListener listener) { bap = listener; }

    public static void bindCombi(Object manager) { combiManager = manager; }

    public static void reset() {
        synchronized (LOCK) {
            known = false;
            map = false;
            source = "none";
        }
    }

    /** BAP lvdsMapIsVisible (Navigation BAP map visibility). */
    public static void visibility(boolean visible) {
        if (!AltScreenModule.mibflowSessionActive()) return;
        synchronized (LOCK) {
            map = visible;
            known = true;
            source = "BAP-map";
        }
    }

    /** Stock request to switch terminal 1: a non-map stock context means the map tab was left. */
    public static void stock(int ctx, int terminal) {
        if (terminal != 1 || ctx < 0 || ctx >= 80) return;
        if (!AltScreenModule.mibflowSessionActive() || AltScreenModule.isClusterContextWriterThread()) return;
        synchronized (LOCK) {
            if (ctx >= 72 && ctx <= 77) {
                map = true;
                source = "stock-map-request";
            } else {
                map = false;
                source = "stock-leave-request";
            }
            known = true;
        }
    }

    public static boolean allowed() {
        if (!AltScreenModule.mibflowSessionActive()) return false;
        Object m = combiManager;
        if (m instanceof IMMICombiScreenChangeManager) {
            try {
                MMICombiDisplayStatus st = ((IMMICombiScreenChangeManager) m).getLastConfirmedDisplayStatus();
                if (st != null) return st.getMainContext() == MMICombiDisplayStatus.MAIN_CONTEXT_NAVIGATION_MAP;
            } catch (Throwable t) { /* fall back to BAP evidence */ }
        }
        synchronized (LOCK) {
            if (known) return map;
        }
        AltScreenCombiBAPListener b = bap;
        if (b != null && b.mibflowCurrentMapVisible()) {
            synchronized (LOCK) { source = "BAP-current-model"; }
            return true;
        }
        return false;
    }

    public static void trace(int keyState) {
        String s; boolean k, m;
        synchronized (LOCK) { s = source; k = known; m = map; }
        Log.w("MIBFlowInput", "state=" + keyState + " evidence=" + s + " known=" + k + " map=" + m);
    }
}
