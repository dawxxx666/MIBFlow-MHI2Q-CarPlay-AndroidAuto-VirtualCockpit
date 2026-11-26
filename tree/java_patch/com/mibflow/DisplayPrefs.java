/*
 * MIBFlow 2.7.2 - display preferences shared by the Quick Menu and GEM:
 *   theme   0 auto (MMI day/night design) / 1 always day / 2 always night  (/mnt/app/root/mibflow_theme)
 *   size    CarPlay: frame 100/125/133 % (mibflow_frame_pct);  Android Auto: map zoom 105/125/150/180/220 dpi
 *           (aa_cluster.dpi; 1.0.2-beta14 - the phone reads it at connect, so a change reconnects AA)
 *   layout  CarPlay: map zones std/lower (mibflow_safe_low.on); Android Auto: insets std/lower (mibflow_aa_zone_low.on)
 *
 * The theme is applied live: NightDayModeHandler (stock class rebuilt, see there) asks effectiveNight()
 * for every MMI day/night update and registers a re-apply hook, so a Quick Menu / GEM change sends the
 * phone its night mode at once (CarPlay: whole session; Android Auto: main screen; the AA cluster map
 * theme is only taken at phone connect).  GEM writes the file; a 2 s watcher notices it.
 *
 * Java 1.4 (car J9: no nanoTime, no replaceFirst).  GPL-3.0-or-later.
 */
package com.mibflow;

import com.luka.carplay.framework.Log;

import java.io.File;
import java.io.FileOutputStream;

public final class DisplayPrefs {
    private static final String TAG = "MIBFlowPrefs";
    public static final String THEME_FILE = "/mnt/app/root/mibflow_theme";
    public static final String CP_FRAME_FILE = "/mnt/app/root/mibflow_frame_pct";
    public static final String AA_DPI_FILE = "/mnt/app/root/aa_cluster.dpi";
    public static final String CP_ZONE_MARKER = "/mnt/app/root/mibflow_safe_low.on";
    public static final String AA_ZONE_MARKER = "/mnt/app/root/mibflow_aa_zone_low.on";

    private static final Object LOCK = new Object();
    private static Runnable reapply;
    private static int mmiNight = -1;          /* -1 unknown, 0 day, 1 night */
    private static int lastTheme = -1;
    private static Thread watcher;

    private DisplayPrefs() { }

    /** 0 auto / 1 day / 2 night. */
    public static int themeState() {
        String v = MenuActions.readFirstLine(THEME_FILE);
        if (v == null) return 0;
        v = v.trim();
        if ("day".equals(v)) return 1;
        if ("night".equals(v)) return 2;
        return 0;
    }

    /** The night flag the phone gets for an MMI update `mmiIsNight` (records it for re-apply). */
    public static boolean effectiveNight(boolean mmiIsNight) {
        synchronized (LOCK) { mmiNight = mmiIsNight ? 1 : 0; }
        /* for GEM "theme auto": run.sh writes the AA theme record from this before a restart */
        writeTmp("/tmp/mibflow_mmi_daynight", mmiIsNight ? "night\n" : "day\n");
        int t = themeState();
        synchronized (LOCK) { lastTheme = t; }
        return t == 1 ? false : (t == 2 ? true : mmiIsNight);
    }

    /** Last MMI design (true = night); false while unknown. */
    public static boolean lastMmiNight() {
        synchronized (LOCK) { return mmiNight == 1; }
    }

    /** NightDayModeHandler registers how to re-send the night mode; starts the GEM watcher. */
    public static void register(Runnable r) {
        synchronized (LOCK) {
            reapply = r;
            if (watcher != null) return;
            watcher = new Thread(new Runnable() {
                public void run() {
                    while (true) {
                        try { Thread.sleep(2000L); } catch (InterruptedException e) { return; }
                        int t = themeState();
                        boolean changed;
                        synchronized (LOCK) { changed = lastTheme != -1 && t != lastTheme && mmiNight != -1; }
                        if (changed) {
                            Log.w(TAG, "theme file changed -> " + t + " (GEM)");
                            reapplyNow();
                        }
                    }
                }
            }, "mibflow-theme-watch");
            watcher.setDaemon(true);
            watcher.start();
        }
    }

    private static void reapplyNow() {
        Runnable r;
        boolean known;
        synchronized (LOCK) { r = reapply; known = mmiNight != -1; }
        if (r == null || !known) return;
        try { r.run(); } catch (Throwable t) { Log.w(TAG, "theme re-apply failed: " + t); }
    }

    /** Quick Menu: auto -> day -> night -> auto.  Returns the new state. */
    public static int cycleTheme() {
        int next = (themeState() + 1) % 3;
        /* run.sh remounts /mnt/app read-write (it may be read-only for the HMI) */
        int rc = MenuActions.runAction(next == 0 ? "theme_auto_quiet" : next == 1 ? "theme_day_quiet" : "theme_night_quiet");
        Log.w(TAG, "theme -> " + (next == 0 ? "auto" : next == 1 ? "day" : "night") + " rc=" + rc);
        reapplyNow();
        return themeState();
    }

    /** 1.0.2-beta14 Android Auto map zoom levels (dpi), Quick Menu values -1 / standard / +1 / +2 / +3. */
    static final int[] AA_ZOOM_DPI = { 105, 125, 150, 180, 220 };

    /** CarPlay: 0 standard / 1 smaller / 2 smallest.  Android Auto: zoom level 0..4 (1 = standard 125 dpi;
     *  an older 90 dpi counts as -1, any other number as the nearest level). */
    public static int sizeState(boolean aa) {
        String v = MenuActions.readFirstLine(aa ? AA_DPI_FILE : CP_FRAME_FILE);
        if (aa) {
            int d = 125;
            try { if (v != null) d = Integer.parseInt(v.trim()); } catch (NumberFormatException e) { d = 125; }
            int best = 1;
            for (int i = 0; i < AA_ZOOM_DPI.length; i++)
                if (Math.abs(AA_ZOOM_DPI[i] - d) < Math.abs(AA_ZOOM_DPI[best] - d)) best = i;
            return best;
        }
        if (v == null) return 0;
        v = v.trim();
        return "125".equals(v) ? 1 : ("133".equals(v) ? 2 : 0);
    }

    /** 1.0 beta3: small VC view: 0 map only / 1 card centre / 2 left / 3 right. */
    public static int smallViewState() {
        if (new File("/mnt/app/root/mibflow_small_cards.off").exists()) return 0;
        String v = MenuActions.readFirstLine("/mnt/app/root/mibflow_small_pos");
        if (v == null) return 1;
        v = v.trim();
        return "left".equals(v) ? 2 : ("right".equals(v) ? 3 : 1);
    }

    /** beta5: "Dodatki" row = more map: 0 standard / 1 +33 % (mibflow_frame_pct 133; other values count as standard). */
    public static int extrasState() {
        String v = MenuActions.readFirstLine(CP_FRAME_FILE);
        return v != null && "133".equals(v.trim()) ? 1 : 0;
    }

    /** 0 standard / 1 lower. */
    public static int zoneState(boolean aa) {
        return new File(aa ? AA_ZONE_MARKER : CP_ZONE_MARKER).exists() ? 1 : 0;
    }

    private static void writeTmp(String path, String text) { write(path, text); }

    private static void write(String path, String text) {
        FileOutputStream o = null;
        try {
            o = new FileOutputStream(path);
            o.write(text.getBytes());
        } catch (Throwable t) {
            Log.w(TAG, "write " + path + " failed: " + t);
        } finally {
            if (o != null) try { o.close(); } catch (Throwable ignored) { }
        }
    }
}
