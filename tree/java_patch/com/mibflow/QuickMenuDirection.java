package com.mibflow;

import com.luka.carplay.framework.Log;

/** Normalizes roller deltas for the 3-row Quick Menu (MIBFlow). */
public final class QuickMenuDirection {
    private QuickMenuDirection() { }

    public static int normalize(int delta, int source) {
        int d = delta % 3;
        if (source == 1) d = -d;   /* raw encoder turns the opposite way to MapScale */
        StringBuffer b = new StringBuffer("source=");
        b.append(source == 1 ? "raw-encoder" : "stock-map-scale");
        b.append(" rawDelta=").append(delta);
        b.append(" normalizedDelta=").append(d);
        Log.w("MIBFlowMenu", b.toString());
        return d;
    }
}
