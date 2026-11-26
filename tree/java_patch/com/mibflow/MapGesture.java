/*
 * MIBFlow left steering-wheel roller (key 40) gesture on the VC map tab:
 *   short press (release before hold)  -> LuKa route-info toggle (or Quick Menu OK)
 *   hold 0.35 s (2.1.2 default; GEM 0.5 s) -> Quick Menu, or classic Phone <-> Audi switch
 *   GEM "FABRYCZNE ~0,8 s"              -> only the cluster's own long-press (state 3)
 */
package com.mibflow;

import com.luka.carplay.core.AltScreenModule;
import com.luka.carplay.framework.Log;

public final class MapGesture {
    private static final String TAG = "MIBFlowMap";
    private volatile long holdMs = 350L;   /* 2.1.2: Features.holdMs(), read at each press */
    private static final MapGesture INSTANCE = new MapGesture();

    public interface Gate { boolean mibflowMapAllowed(); }

    private Gate owner;
    private int session;
    private long pressedAt;
    private boolean consumed;
    private Thread holdThread;

    private MapGesture() { }

    public static void key(Gate gate, int state) {
        InputSurface.trace(state);
        try {
            Log.w(TAG, "KEY40 state=" + state + " session=" + AltScreenModule.mibflowSessionActive()
                + " mapAllowed=" + gate.mibflowMapAllowed());
            INSTANCE.event(gate, state);
        } catch (Throwable t) {
            cancel(gate);
            Log.w(TAG, "gesture failed: " + t);
        }
    }

    public static void cancel(Gate gate) {
        synchronized (INSTANCE) {
            if (INSTANCE.owner == gate) INSTANCE.clear();
        }
    }

    private synchronized void event(final Gate gate, int state) {
        if (state == 1) {
            clear();
            if (AltScreenModule.mibflowSessionActive() && gate.mibflowMapAllowed()) {
                owner = gate;
                session = AltScreenModule.mibflowSession();
                consumed = false;
                pressedAt = System.currentTimeMillis();
                holdMs = Features.holdMs();
                Log.w(TAG, "NATIVE_PRESS key40");
                if (Features.on(Features.HOLD_NATIVE)) {
                    Log.w(TAG, "HOLD_TIMER off (GEM: native cluster long-press)");
                } else {
                    final int gen = session;
                    Thread t = new Thread(new Runnable() {
                        public void run() { holdLoop(gate, gen, Thread.currentThread()); }
                    }, "mibflow-hold");
                    t.setDaemon(true);
                    holdThread = t;
                    try { t.start(); Log.w(TAG, "HOLD_TIMER armed " + holdMs + "ms"); }
                    catch (Throwable e) { holdThread = null; Log.w(TAG, "HOLD_TIMER unavailable"); }
                }
            }
            return;
        }
        if (state == 3) {
            if (owner == gate && !consumed && valid(session) && gate.mibflowMapAllowed()) {
                Log.w(TAG, "NATIVE_LONG key40 state=3");
                fire();
            }
            return;
        }
        if (state == 0 && owner == gate) {
            boolean shortPress = !consumed && valid(session) && gate.mibflowMapAllowed();
            clear();
            if (shortPress) {
                Log.w(TAG, "NATIVE_SHORT_RELEASE key40");
                AltScreenModule.onSteeringWheelOkPressed();
            }
        }
    }

    private void holdLoop(Gate gate, int gen, Thread self) {
        try {
            Thread.sleep(holdMs);
            while (holdTick(gate, gen, self)) Thread.sleep(50L);
        } catch (Throwable t) { /* daemon */ }
    }

    private synchronized boolean holdTick(Gate gate, int gen, Thread self) {
        if (holdThread != self || owner != gate || consumed) return false;
        long now = System.currentTimeMillis();
        if (!valid(gen) || now < pressedAt) {
            Log.w(TAG, "HOLD_CANCEL context/session changed");
            clear();
            return false;
        }
        if (now - pressedAt < holdMs) return true;
        holdThread = null;
        Log.w(TAG, "NATIVE_LONG key40 timer=" + holdMs + "ms");
        try { fire(); } catch (Throwable t) { clear(); Log.w(TAG, "hold failed: " + t); }
        return false;
    }

    private void fire() {
        if (owner == null || !owner.mibflowMapAllowed()) {
            Log.w(TAG, "HOLD_CANCEL map surface no longer allowed before fire");
            clear();
            return;
        }
        consumed = true;
        QuickMenu.onLongPress(session);
    }

    private static boolean valid(int gen) {
        return gen == AltScreenModule.mibflowSession() && AltScreenModule.mibflowSessionActive();
    }

    private void clear() {
        holdThread = null;
        owner = null;
        consumed = false;
    }
}
