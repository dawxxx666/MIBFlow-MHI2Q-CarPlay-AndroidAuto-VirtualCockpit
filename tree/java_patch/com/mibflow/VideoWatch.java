package com.mibflow;

import com.luka.carplay.framework.Log;

/**
 * MIBFlow 1.0.1 diagnostics (no behaviour change): did the phone's Virtual Cockpit
 * map video (AirPlay stream 111) ever reach the cluster renderer in this CarPlay session?
 *
 * The renderer's VIDEO_ON event is the only proof that H.264 arrived and was decoded:
 * route arrows, suggestUI or showUI rc=0 are not.  A friend's unit (log 2026-11-18)
 * ran seven sessions without a single frame because the firewall dropped TCP 6031,
 * and nothing in the normal logs said so.  Now the normal log says, once per session,
 * either when the first picture came, or that none came and what can cause it.
 * Diagnostics only: it never switches maps or hides anything.
 */
public final class VideoWatch {
    private static final String TAG = "MIBFlowVideo";
    static long WAIT_MS = 25000L;

    private static final Object LOCK = new Object();
    private static int session;          /* current CarPlay session, 0 = none */
    private static long startedAt;
    private static boolean seen;         /* VIDEO_ON reported in this session */

    private VideoWatch() { }

    /** A CarPlay session started (not Android Auto). */
    public static void sessionStart(final int s) {
        synchronized (LOCK) {
            session = s;
            startedAt = System.currentTimeMillis();
            seen = false;
        }
        try {
            Thread t = new Thread(new Runnable() {
                public void run() {
                    try { Thread.sleep(WAIT_MS); } catch (InterruptedException e) { return; }
                    check(s);
                }
            }, "mibflow-video-watch");
            t.setDaemon(true);
            t.start();
        } catch (Throwable t) {
            Log.w(TAG, "video watch not started: " + t);
        }
    }

    /** The session ended (phone gone or Android Auto). */
    public static void sessionStop() {
        synchronized (LOCK) { session = 0; }
    }

    /** Renderer state for the current session: video = VIDEO_ON. */
    public static void rendererState(boolean video) {
        long ms;
        int s;
        synchronized (LOCK) {
            if (!video || seen || session == 0) return;
            seen = true;
            s = session;
            ms = System.currentTimeMillis() - startedAt;
        }
        Log.w(TAG, "VIDEO_FIRST session=" + s + " cluster map video from the phone after " + ms + " ms");
    }

    static void check(int s) {
        synchronized (LOCK) {
            if (session != s || seen) return;
        }
        Log.w(TAG, "VIDEO_NONE session=" + s + " no cluster map video from the phone " + (WAIT_MS / 1000)
                + " s after the session started. Possible causes: firewall drops TCP 6031"
                + " (GEM -> MIBFlow -> Serwis shows the port state), the phone did not open the map stream"
                + " (iOS / CarPlay pairing), or the cluster renderer did not start. Map choice: "
                + (MapPreference.loadAudi() ? "AUDI" : "PHONE"));
    }

    /* host tests */
    static boolean seenForTest() { synchronized (LOCK) { return seen; } }
}
