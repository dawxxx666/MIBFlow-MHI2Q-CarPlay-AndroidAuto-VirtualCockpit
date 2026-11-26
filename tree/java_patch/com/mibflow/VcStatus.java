/*
 * MIBFlow 2.0.3 VC diagnostics: the Java side of "who owns the Virtual Cockpit view".
 * 2.0.6: re-stamped every 2 s (heartbeat) so the summary can check freshness.
 * One small file, /tmp/mibflow_vc_java.status, rewritten (tmp + rename) whenever the
 * AltScreen context decision or its application changes.  Best effort, never throws.
 */
package com.mibflow;

import java.io.File;
import java.io.FileOutputStream;
import java.text.SimpleDateFormat;
import java.util.Date;

public final class VcStatus {
    private static final String PATH = "/tmp/mibflow_vc_java.status";
    private static String last = "";

    private VcStatus() { }

    public static String ctxName(int ctx) {
        switch (ctx) {
            case 80: return "80 CarPlay map + MIBFlow/LuKa arrows";
            case 81: return "81 CarPlay map only";
            case 82: return "82 Audi map + CarPlay arrows";
            case 74: return "74 stock Audi (CarPlay not on VC)";
            case -1: return "-1 not applied yet";
            default: return String.valueOf(ctx);
        }
    }

    public static synchronized void publish(boolean connected, boolean video, boolean navActive, boolean manualAudi,
                                            boolean mapsOnCluster, boolean rgiEnabled, int desired, int applied) {
        try {
            StringBuffer b = new StringBuffer(256);
            b.append("phone_session=").append(connected || video ? 1 : 0)
             .append("\nroute_active=").append(navActive ? 1 : 0)
             .append("\nroller_audi_map=").append(manualAudi ? 1 : 0)
             .append("\nmmi_maps_on_cluster=").append(mapsOnCluster ? 1 : 0)
             .append("\nmmi_route_guidance=").append(rgiEnabled ? 1 : 0)
             .append("\nquick_menu_open=").append(QuickMenu.isOpenRelaxed() ? 1 : 0)
             .append("\nvc_wanted=").append(ctxName(desired))
             .append("\nvc_applied=").append(ctxName(applied)).append('\n');
            String body = b.toString();
            if (body.equals(last)) return;
            last = body;
            writeLocked(body);
            startHeartbeat();
        } catch (Throwable ignored) { }
    }

    /* 2.0.6: "written" must prove the reporter is alive, not only that something changed.
     * publish() runs on every decision change; between changes the SAME last decision is
     * re-stamped every 2 s, so a stale timestamp really means "Java reporter not running". */
    private static boolean heartbeat;

    private static synchronized void writeLocked(String body) {
        writeStatus(PATH, "written=" + new SimpleDateFormat("HH:mm:ss").format(new Date()) + "\n" + body
            + "nav_owner=" + navOwnerName(navOwner) + "\n");
    }

    /* 2.1.1 passive observer: who owns NAVIGATION in CarPlay's AppState (ID 2) as the DSI
     * delivers it, BEFORE LuKa's navignore seam replaces it.  Log + status line only; nothing
     * acts on it (input for a later decision about the Audi/CarPlay navigation hand-over). */
    private static volatile int navOwner = -1;

    static String navOwnerName(int owner) {
        switch (owner) {
            case -1: return "unknown (no AppState NAVI seen)";
            case 0: return "0 none";
            case 1: return "1 car (MMI navigation)";
            case 2: return "2 phone (CarPlay navigation)";
            default: return String.valueOf(owner);
        }
    }

    /** Called from the DSI listener thread; cheap, never throws. */
    public static void noteNavOwner(int owner, int speech) {
        try {
            if (owner == navOwner) return;
            int before = navOwner;
            navOwner = owner;
            com.luka.carplay.framework.Log.i("MIBFlowNavOwner",
                "AppState NAVI owner " + navOwnerName(before) + " -> " + navOwnerName(owner) + " speech=" + speech);
        } catch (Throwable ignored) { }
    }

    /** MIBFlow 2.1.0: small /tmp status file.  /tmp on the MMI is /dev/shmem, where rename()
     * is NOT supported (no file ever appeared in 2.0.3-2.0.9 car logs): tmp + rename is tried
     * first (atomic where it works, e.g. host tests) and a DIRECT single write is the fallback.
     * A reader may then see a half-written file for an instant; the summary tolerates that. */
    public static void writeStatus(String path, String text) {
        try {
            byte[] data = text.getBytes("UTF-8");
            File tmp = new File(path + ".tmp");
            boolean renamed = false;
            try {
                FileOutputStream o = new FileOutputStream(tmp);
                try { o.write(data); } finally { o.close(); }
                renamed = tmp.renameTo(new File(path));
            } catch (Throwable t) { renamed = false; }
            if (!renamed) {
                tmp.delete();
                FileOutputStream o = new FileOutputStream(path);
                try { o.write(data); } finally { o.close(); }
            }
        } catch (Throwable ignored) { }
    }

    /* 2.0.9: the GEM test option is only a file; when it is switched ON while Route Guidance
     * is OFF, re-apply at once (releases a hold already waiting for Fct44, layers to 0).
     * Called from the heartbeat thread only, never under VcStatus/AltScreenModule locks. */
    private static int fastOffSeen = -1;

    static void watchFastOff() {
        try {
            int now = Features.fastGuidanceOff() ? 1 : 0;
            int before = fastOffSeen;
            fastOffSeen = now;
            if (before == 0 && now == 1 && Features.fastOffActive()) {
                com.luka.carplay.framework.Log.i("MIBFlowVcStatus", "fast guidance OFF test option switched ON - re-applying");
                com.luka.carplay.core.AltScreenModule.onSettingsChanged();
            }
        } catch (Throwable t) { /* diagnostics thread: never throw */ }
    }

    private static void startHeartbeat() {
        if (heartbeat) return;      /* caller holds the class lock */
        heartbeat = true;
        try {
            Thread t = new Thread(new Runnable() {
                public void run() {
                    while (true) {
                        try { Thread.sleep(2000L); } catch (InterruptedException e) { return; }
                        synchronized (VcStatus.class) { if (last.length() > 0) writeLocked(last); }
                        watchFastOff();     /* outside the class lock: it may take AltScreenModule.LOCK */
                        SettingsRequest.poll();   /* 2.1.0: GEM / default requests for MMI settings */
                    }
                }
            }, "MIBFlowVcStatus");
            t.setDaemon(true);
            t.start();
        } catch (Throwable t) { heartbeat = false; }
    }
}
