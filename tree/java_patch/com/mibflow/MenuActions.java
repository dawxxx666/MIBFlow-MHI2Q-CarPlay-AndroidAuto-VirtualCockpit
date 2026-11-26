/*
 * MIBFlow Quick Menu actions, applied after the menu closed:
 *   row 0  Phone <-> Audi map (live, this session)
 *   row 1  CarPlay guidance VC+HUD on/off  -> LuKa's MMI setting "Route Guidance"
 *   row 2  CarPlay cards on the map Hidden/Shown -> LuKa's MMI setting "Map Cards during
 *          Guidance" (alt_url), 2.1.1: the only cards switch (MMI, Quick Menu and GEM agree)
 */
package com.mibflow;

import com.luka.carplay.connectivity.CarPlaySettingsUi;
import com.luka.carplay.core.AltScreenModule;
import com.luka.carplay.framework.Log;

import java.io.BufferedReader;
import java.io.File;
import java.io.FileReader;

public final class MenuActions {
    private static final String TAG = "MIBFlowAction";
    private static final String RUN = "/mnt/app/eso/hmi/engdefs/scripts/carplay/run.sh";

    private MenuActions() { }

    /** 0 = VC+HUD on, 1 = off. */
    public static int guidanceState() {
        return CarPlaySettingsUi.isRgiEnabled() ? 0 : 1;
    }

    /** LuKa's alt_url: 0 = Hidden while guidance arrows are live, 1 = Shown always. */
    public static int overlaysState() {
        try {
            return CarPlaySettingsUi.getAltUrlMode() == CarPlaySettingsUi.ALT_URL_CARDS_ALWAYS ? 1 : 0;
        } catch (Throwable t) { return 0; }
    }

    /** 0 left / 1 centre / 2 right (LuKa's MMI "Position"). */
    public static int alignState() {
        try { return CarPlaySettingsUi.getAltLayout(); } catch (Throwable t) { return 1; }
    }

    /** 0 = always next maneuver, 1 = follow road when far. */
    public static int farState() {
        try { return CarPlaySettingsUi.isRgiFarStraight() ? 1 : 0; } catch (Throwable t) { return 0; }
    }

    /** 5 rows only when the RED maneuver_render reported itself (the classic one draws 3). */
    public static int menuRows() {
        String v = readFirstLine("/tmp/mibflow_maneuver_variant");
        boolean red = "variant=red".equals(v);
        /* 2.6.0 Android Auto: phone cards, their position and "when far" belong to the iPhone
         * card scene, so the AA menu has two rows only (map Phone<->Audi, arrows VC+HUD) and
         * needs the RED renderer (the classic one always draws 3 rows). 0 = no menu. */
        if (com.luka.carplay.core.CarPlayApp.isAndroidAutoActive()) {
            if (!red || new File(AA_MENU_OFF_MARKER).exists()) return 0;
            return AA_IDS.length;          /* 1.0.2-beta14: map, arrows, theme, zoom, layout */
        }
        return red ? CP_IDS.length : 3;    /* 2.7.2: + theme */
    }

    /* 2.7.2: global row ids (the renderer's sprite set): 0 map, 1 arrows, 2 cards, 3 card position,
     * 4 when far, 5 theme, 6 size, 7 map layout, 8 small view, 9 card extras.  Lists are in menu order; positions 0/1 are map/arrows
     * in every list, so QuickMenu's "row 1 = arrows" handling stays valid. */
    /* 1.0.2-beta10: rows that restart the phone connection (CarPlay "more map" 9, AA size 6) left the
     * Quick Menu - people took the restart for a fault.  They stay in GEM. */
    static final int[] CP_IDS = { 0, 1, 2, 3, 4, 5, 8 };
    /* 1.0.2-beta14: the Android Auto zoom (6) is back, with a note on the menu that AA reconnects
     * (the phone reads the density only at connect; there is no live zoom for the cluster). */
    static final int[] AA_IDS = { 0, 1, 5, 6, 7 };

    /** 1.0.2-beta14: rows whose click changes the value in the open menu (Android Auto zoom). */
    public static boolean staysOpen(int pos) {
        return rowId(pos) == 6 && com.luka.carplay.core.CarPlayApp.isAndroidAutoActive();
    }

    /** Global row id of list position `row` for the current phone type. */
    public static int rowId(int row) {
        boolean aa = com.luka.carplay.core.CarPlayApp.isAndroidAutoActive();
        int[] ids = aa ? AA_IDS : CP_IDS;
        return row >= 0 && row < ids.length ? ids[row] : row;
    }

    /** The current list's ids (renderer packet [16..]). */
    public static int[] rowIds(int n) {
        boolean aa = com.luka.carplay.core.CarPlayApp.isAndroidAutoActive();
        int[] src = aa ? AA_IDS : CP_IDS;
        int[] out = new int[n];
        for (int i = 0; i < n; i++) out[i] = i < src.length && n == src.length ? src[i] : i;
        return out;
    }

    /** 2.6.0: service switch (GEM) that turns the Android Auto Quick Menu off. */
    public static final String AA_MENU_OFF_MARKER = "/mnt/app/root/mibflow_aa_quickmenu.off";

    public static String rowName(int row) {
        switch (rowId(row)) {
            case 0: return "map";
            case 1: return "guidance";
            case 2: return "cards";
            case 3: return "map position";
            case 4: return "when far";
            case 5: return "theme";
            case 6: return "size";
            case 7: return "map layout";
            case 8: return "small view";
            case 9: return "card extras";
            default: return "row " + row;
        }
    }

    public static boolean apply(int pos, int session) {
        if (!AltScreenModule.mibflowSessionActive() || AltScreenModule.mibflowSession() != session) return false;
        int row = rowId(pos);
        try {
            if (row == 5) {             /* theme: auto -> day -> night (live, no reconnect) */
                int before = DisplayPrefs.themeState();
                int after = DisplayPrefs.cycleTheme();
                Log.w(TAG, "theme before=" + before + " after=" + after);
                /* 1.0.2: Android Auto follows at once on both screens too (the cluster map gets
                 * Automatic and the phone takes the night mode Java sends) - no reconnect. */
                return after != before;
            }
            if (row == 6 || row == 7) { /* Android Auto size (reconnect) / layout (live, 1.0) */
                boolean aa = com.luka.carplay.core.CarPlayApp.isAndroidAutoActive();
                if (!aa) return false;
                int before = row == 6 ? DisplayPrefs.sizeState(true) : DisplayPrefs.zoneState(true);
                int next = row == 6 ? (before + 1) % DisplayPrefs.AA_ZOOM_DPI.length : (before == 0 ? 1 : 0);
                String act = row == 6 ? "aa_size_" + DisplayPrefs.AA_ZOOM_DPI[next]       /* -1, std, +1, +2, +3, -1 ... */
                                      : (next == 0 ? "aa_zone_std" : "aa_zone_low");
                int rc = run(act + "_quiet");
                int after = row == 6 ? DisplayPrefs.sizeState(true) : DisplayPrefs.zoneState(true);
                /* 1.0: the layout goes to the phone live (the hook re-reads aa_cluster.insets and sends
                 * a 0x8009, like a view change); only the size (density) needs a reconnect. */
                boolean reconnect = row == 6;
                Log.w(TAG, rowName(pos) + " before=" + before + " after=" + after + " rc=" + rc
                        + (reconnect ? "; Android Auto reconnects" : "; applied live"));
                if (after != before && reconnect) scheduleReconnect("aa_reconnect");
                return after != before;
            }
            if (row == 8) {             /* 1.0 beta3: small VC views: map only -> centre -> left -> right (live) */
                int before = DisplayPrefs.smallViewState();
                int next = (before + 1) % 4;
                int rc = run(next == 0 ? "smallview_map" : next == 1 ? "smallview_center" : next == 2 ? "smallview_left" : "smallview_right");
                int after = DisplayPrefs.smallViewState();
                Log.w(TAG, "small view before=" + before + " after=" + after + " rc=" + rc);
                return after != before;
            }
            if (row == 9) {             /* beta5: more map standard <-> +33 %; CarPlay restarts after the menu */
                int before = DisplayPrefs.extrasState();
                int next = before == 0 ? 1 : 0;
                int rc = run(next == 0 ? "map_100_quiet" : "map_133_quiet");
                int after = DisplayPrefs.extrasState();
                Log.w(TAG, "more map before=" + before + " after=" + after + " rc=" + rc + "; CarPlay reconnects");
                if (after != before) scheduleReconnect("cp_reconnect");
                return after != before;
            }
            if (row == 0) {
                boolean before = AltScreenModule.isManualAudi();
                boolean ok = AltScreenModule.mibflowToggleMap(session) && before != AltScreenModule.isManualAudi();
                Log.w(TAG, ok ? "MAP applied" : "MAP rejected");
                return ok;
            }
            if (row == 1) {             /* VC+HUD <-> OFF */
                int before = guidanceState();
                if (before == 0) {
                    CarPlaySettingsUi.selectRgiEnabled(0, "quick_menu");
                    CarPlaySettingsUi.showRgiEnabled(0);
                } else {
                    CarPlaySettingsUi.selectRgiEnabled(1, "quick_menu");
                    CarPlaySettingsUi.showRgiEnabled(1);
                }
                /* the VC composition follows at once (map only <-> arrows); the menu's own
                 * close path reconciles again */
                com.luka.carplay.core.AltScreenModule.mibflowReconcile();
                int after = guidanceState();
                Log.w(TAG, "guidance before=" + before + " after=" + after);
                return after != before;
            }
            if (row == 3) {             /* map position: left -> centre -> right -> left */
                int before = alignState();
                int next = (before + 1) % 3;
                CarPlaySettingsUi.selectAltLayout(next);
                CarPlaySettingsUi.showAltLayout(next);
                Log.w(TAG, "map position before=" + before + " after=" + alignState());
                return alignState() == next;
            }
            if (row == 4) {             /* when far: next maneuver <-> follow road */
                int before = farState();
                int next = before == 0 ? 1 : 0;
                CarPlaySettingsUi.selectRgiFar(next);
                CarPlaySettingsUi.showRgiFar(next);
                Log.w(TAG, "when far before=" + before + " after=" + farState());
                return farState() == next;
            }
            if (row == 2) {             /* cards: Hidden <-> Shown (LuKa's setter: stored, MMI, hook) */
                int before = overlaysState();
                int next = before == 0 ? CarPlaySettingsUi.ALT_URL_CARDS_ALWAYS : CarPlaySettingsUi.ALT_URL_MAP_WHEN_RGI;
                CarPlaySettingsUi.selectAltUrl(next);
                CarPlaySettingsUi.showAltUrl(next);
                int after = overlaysState();
                Log.w(TAG, "cards before=" + before + " after=" + after);
                return after != before;
            }
        } catch (Throwable t) {
            Log.w(TAG, "action failed: " + t);
        }
        return false;
    }

    /** Last Quick Menu action outcome for GEM "Diagnostyka obrazu VC" (/tmp, best effort). */
    public static void reportResult(String what, boolean ok, String detail) {
        reportResult(what, ok ? "OK" : "FAILED", detail);
    }

    /** result: OK / FAILED / SAVED (setting stored; real effect confirmed elsewhere). */
    public static void reportResult(String what, String result, String detail) {
        VcStatus.writeStatus("/tmp/mibflow_menu_action.status",
            "written=" + new java.text.SimpleDateFormat("HH:mm:ss").format(new java.util.Date())
            + "\naction=" + what + "\nresult=" + result + "\ndetail=" + detail + "\n");
    }

    /** 2.7.2: after a setting that the phone reads only at connect, restart the phone session once the
     *  Quick Menu has closed (run.sh stops gal / dio_manager; the MMI restarts it and resets the port). */
    static void scheduleReconnect(final String action) {
        /* One restart per burst of clicks, bound to the phone session it was requested for:
         *  - every request moves the deadline 2.5 s out (latest action and owner pid win);
         *  - run.sh gets that owner pid and leaves a NEWER session alone (pid changed = reconnected);
         *  - while a restart runs, further requests are dropped (their setting is already saved and the
         *    new session reads it at connect);  the pending flag is cleared only after run.sh returns. */
        String owner = ownerPid(readFirstLine(action.startsWith("aa") ? "/tmp/aa_supervisor.owner" : "/tmp/carplay_supervisor.owner"));
        if (owner == null) {
            /* fail closed (audit F02): without the session's pid run.sh would stop whatever runs then,
             * possibly a NEWER session - the setting is saved and applies at the next connection */
            Log.w(TAG, "reconnect: OWNER_UNKNOWN for " + action + " - no automatic restart; applies at the next connection");
            return;
        }
        synchronized (RECONNECT_LOCK) {
            if (reconnectRunning) { Log.w(TAG, "reconnect: " + action + " dropped (a restart is running)"); return; }
            reconnectAction = action;
            reconnectOwner = owner;
            reconnectAt = System.currentTimeMillis() + 2500L;
            if (reconnectPending) { Log.w(TAG, "reconnect: merged (" + action + " owner=" + owner + ")"); return; }
            reconnectPending = true;
        }
        Thread t = new Thread(new Runnable() {
            public void run() {
                String act, own;
                try {
                    while (true) {
                        long wait;
                        long now = System.currentTimeMillis();
                        /* 1.0.2-beta15: the Android Auto zoom steps in the open Quick Menu; reconnect once
                         * the menu is closed (1 s later), not 2.5 s after the first click (car test
                         * 2026-11-22: one click restarted AA while the driver was still choosing).
                         * At most 20 s after the last click even if the menu stays open. */
                        if (QuickMenu.isOpenRelaxed()) {
                            synchronized (RECONNECT_LOCK) {
                                if (now < reconnectAt - 2500L + 20000L) {
                                    menuWasOpen = true;
                                    wait = -1L;
                                } else wait = 0L;
                            }
                            if (wait < 0L) { Thread.sleep(250L); continue; }
                        } else if (menuWasOpen) {
                            menuWasOpen = false;
                            synchronized (RECONNECT_LOCK) { reconnectAt = Math.max(reconnectAt, now + 1000L); }
                        }
                        synchronized (RECONNECT_LOCK) {
                            wait = reconnectAt - System.currentTimeMillis();
                            if (wait <= 0L || wait > 10000L) {
                                act = reconnectAction; own = reconnectOwner; reconnectRunning = true;
                                break;
                            }
                        }
                        Thread.sleep(Math.min(wait, 500L));
                    }
                    int rc = own == null || own.length() == 0 ? -2 : MenuActions.run(act, own);   /* never without a pid */
                    Log.w(TAG, "reconnect: " + act + " owner=" + own + " rc=" + rc);
                } catch (InterruptedException e) {
                    /* abandoned */
                } finally {
                    synchronized (RECONNECT_LOCK) { reconnectPending = false; reconnectRunning = false; }
                }
            }
        }, "mibflow-reconnect");
        t.setDaemon(true);
        t.start();
    }

    /** A positive decimal pid (as written by the startup wrappers), else null. */
    static String ownerPid(String raw) {
        if (raw == null) return null;
        String v = raw.trim();
        if (v.length() == 0 || v.length() > 10) return null;
        for (int i = 0; i < v.length(); i++) {
            char c = v.charAt(i);
            if (c < '0' || c > '9') return null;
        }
        long n = Long.parseLong(v);
        return n > 1L && n <= Integer.MAX_VALUE ? v : null;
    }

    /** 1.0.2-beta14: an Android Auto reconnect is scheduled or running (Quick Menu shows a note). */
    public static boolean aaReconnectPending() {
        synchronized (RECONNECT_LOCK) {
            return reconnectPending && reconnectAction != null && reconnectAction.startsWith("aa");
        }
    }

    private static final Object RECONNECT_LOCK = new Object();
    private static boolean menuWasOpen;
    private static boolean reconnectPending;
    private static boolean reconnectRunning;
    private static String reconnectOwner;
    private static long reconnectAt;
    private static String reconnectAction;

    /** run.sh action from Java (it remounts /mnt/app read-write where needed). */
    public static int runAction(String action) { return run(action); }

    private static int run(String action) { return run(action, null); }

    /** 2.7.2: optional second argument (the owner pid for *_reconnect). */
    private static int run(String action, String arg) {
        Process p = null;
        try {
            p = Runtime.getRuntime().exec(arg == null || arg.length() == 0
                ? new String[] { "/bin/sh", RUN, action }
                : new String[] { "/bin/sh", RUN, action, arg });
            long start = System.currentTimeMillis();
            while (true) {
                try { return p.exitValue(); }
                catch (IllegalThreadStateException busy) {
                    long el = System.currentTimeMillis() - start;
                    if (el < 0L || el > 15000L) {   /* 2.7.2: a reconnect waits up to 6 s */
                        p.destroy();
                        Log.w(TAG, "action timeout " + action);
                        return -1;
                    }
                    Thread.sleep(25L);
                }
            }
        } catch (Throwable t) {
            Log.w(TAG, "action " + action + " failed: " + t);
            return -1;
        } finally {
            if (p != null) {
                try { p.getInputStream().close(); } catch (Throwable ignored) { }
                try { p.getErrorStream().close(); } catch (Throwable ignored) { }
                try { p.getOutputStream().close(); } catch (Throwable ignored) { }
            }
        }
    }

    static String readFirstLine(String path) {
        BufferedReader r = null;
        try {
            r = new BufferedReader(new FileReader(path));
            String s = r.readLine();
            return s == null ? "" : s.trim();
        } catch (Throwable t) {
            return "";
        } finally {
            if (r != null) { try { r.close(); } catch (Throwable ignored) { } }
        }
    }
}
