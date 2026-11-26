package com.mibflow;

import com.luka.carplay.framework.Log;

import de.audi.atip.hmi.view.IDisplayManager;

import java.lang.reflect.Field;

/** OEM-confirmed active context of terminal 1 (requested == confirmed and answered), or -1. */
public final class ContextState {
    private static Field confirmed;
    private static Field requested;
    private static volatile Field answered;
    private static volatile boolean warned;

    private ContextState() { }

    private static synchronized void fields() throws Exception {
        if (answered != null) return;
        Class c = Class.forName("de.audi.tghu.fwhmi.DisplayManager");
        Field a = c.getDeclaredField("lastRequestAnswered");
        Field cf = c.getDeclaredField("confirmedActiveContext");
        Field rq = c.getDeclaredField("requestedContexts");
        a.setAccessible(true);
        cf.setAccessible(true);
        rq.setAccessible(true);
        confirmed = cf;
        requested = rq;
        answered = a;
    }

    public static int read(IDisplayManager dm) {
        if (dm == null) return -1;
        try {
            synchronized (dm) {
                fields();
                boolean[] ans = (boolean[]) answered.get(dm);
                int[] conf = (int[]) confirmed.get(null);
                int[] req = (int[]) requested.get(null);
                if (ans == null || conf == null || req == null || ans.length < 2 || conf.length < 2
                        || req.length < 2 || !ans[1] || conf[1] != req[1]) return -1;
                return conf[1];
            }
        } catch (Throwable t) {
            if (!warned) {
                warned = true;
                try { Log.w("MIBFlowContext", "OEM confirmation unavailable; deferring custom presentation"); }
                catch (Throwable ignored) { }
            }
            return -1;
        }
    }
}
