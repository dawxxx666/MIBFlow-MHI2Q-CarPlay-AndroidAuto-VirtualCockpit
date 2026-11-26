/*
 * MIBFlow 2.1.2: the Audi cluster map keeps its own zoom while CarPlay covers the VC.
 * LuKa already sends the steering-wheel roller to CarPlay only; the hidden Audi map still
 * changed its scale by itself (Audi navigation auto zoom, logs 019-021), so after switching
 * back it looked zoomed.  The zoom level is remembered when the CarPlay map takes the VC and
 * restored when the Audi map is shown again (Quick Menu MAPA VC: AUDI, or CarPlay ends).
 * Released under GPL-3.0 as part of MIBFlow; LuKa base (c) 2026 LuKa (@LuKa_dev).
 */
package com.mibflow;

import com.luka.carplay.framework.Log;
import de.audi.tghu.navi.app.cluster.ClusterService;

public final class AudiZoom {
    private static final String TAG = "MIBFlowAudiZoom";
    static volatile float saved = Float.NaN;

    private AudiZoom() { }

    public static void takeover() {
        try {
            float z = ClusterService.mibflowKombiZoom();
            saved = z;
            Log.w(TAG, "CarPlay map takes the VC; Audi map zoom kept at " + z);
        } catch (Throwable t) { /* never break the context switch */ }
    }

    public static void handBack() {
        try {
            float want = saved;
            saved = Float.NaN;
            if (want != want) return;                        /* NaN: nothing remembered */
            float now = ClusterService.mibflowKombiZoom();
            if (now == now && Math.abs(now - want) < 0.001f) {
                Log.w(TAG, "Audi map shown again; zoom unchanged " + now);
                return;
            }
            boolean ok = ClusterService.mibflowSetKombiZoom(want);
            Log.w(TAG, "Audi map shown again; zoom " + now + " -> " + want + " restored=" + ok);
        } catch (Throwable t) { /* diagnostics only */ }
    }
}
