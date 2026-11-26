/*
 * MIBFlow 2.0 feature markers (GEM-controlled files on /mnt/app).
 * Released under GPL-3.0 as part of MIBFlow; LuKa base (c) 2026 LuKa (@LuKa_dev).
 */
package com.mibflow;

import java.io.File;

public final class Features {
    public static final String QUICKMENU_CLASSIC = "/mnt/app/root/mibflow_quickmenu.off";
    public static final String MENU_NATIVE_1X = "/mnt/app/root/mibflow_menu_native1x.on";
    public static final String HOLD_NATIVE = "/mnt/app/root/mibflow_hold_native.on";
    public static final String ETA_ON = "/mnt/app/root/mibflow_eta.on";
    public static final String SURFACE = "/mnt/app/root/mibr-carplay111-nav.surface";
    public static final String REACQUIRE = "/tmp/mibr-alt111-gen2-reacquire";
    public static final String SIRI_SHORT = "/mnt/app/carplay_siri_short.on";
    /* 1.0.2-beta15: the short voice-key press opens the phone assistant BY DEFAULT (Siri / Google
     * Assistant); GEM turns it off with these markers.  The old .on markers no longer matter. */
    public static final String SIRI_SHORT_OFF = "/mnt/app/root/mibflow_siri_short.off";
    /** 1.0.2: short wheel voice-key press starts the Google Assistant in Android Auto (GEM, default OFF).
     *  Not final: host test (AAAssistT) points it at a temp file. */
    public static String AA_ASSIST_SHORT = "/mnt/app/root/mibflow_aa_assist_short.off";
    /* 2.1.2: Quick Menu opens after 0.35 s (default) or 0.5 s (GEM, as up to 2.1.1). */
    public static final String MENU_HOLD_SLOW = "/mnt/app/root/mibflow_menu_hold_slow.on";
    /* 2.0.8 experiment (GEM, default OFF): after the USER switches Route Guidance OFF, drop the
     * arrows + KDK backing at once instead of waiting for the VC's Fct44 fade-out. */
    public static final String FAST_GUIDANCE_OFF = "/mnt/app/root/mibflow_fast_guidance_off.on";
    private static volatile boolean fastOffCached;
    private static volatile long fastOffCheckedAt;

    private Features() { }

    public static boolean on(String path) {
        try { return new File(path).exists(); } catch (Throwable t) { return false; }
    }

    /** Roller hold before the Quick Menu / Phone<->Audi switch. */
    public static long holdMs() { return on(MENU_HOLD_SLOW) ? 500L : 350L; }

    /** 2.0.8 experiment marker, re-read at most every 2 s (called from the layer apply path). */
    public static boolean fastGuidanceOff() {
        long now = System.currentTimeMillis();
        long at = fastOffCheckedAt;
        if (at == 0L || now < at || now - at > 2000L) {
            fastOffCached = on(FAST_GUIDANCE_OFF);
            fastOffCheckedAt = now;
        }
        return fastOffCached;
    }

    /** beta6: the fast-OFF test was retired (menu option removed). A leftover marker from older versions is ignored. */
    public static boolean fastOffActive() { return false; }

    /** Short press of the steering-wheel voice key opens Siri (GEM, default OFF). */
    public static boolean siriShortPress() { return !on(SIRI_SHORT_OFF); }
    public static boolean aaAssistShortPress() { return !on(AA_ASSIST_SHORT); }
    /** 1.0.2-beta11 TEST: console keys NAV/MEDIA/TEL/RADIO send Android Auto key codes (GEM, default OFF). */
    /* 1.0.2-beta15: Android Auto console keys on by default (GEM off marker), like CarPlay. */
    /* 1.0.2 (Dawid 2026-11-22: people did not expect it): OFF by default again, GEM on marker.
     * A leftover .off marker from beta15-17 means OFF too, so it is simply ignored. */
    public static String AA_CONSOLE_KEYS = "/mnt/app/root/mibflow_aa_console_keys.on";
    public static boolean aaConsoleKeys() { return on(AA_CONSOLE_KEYS); }
    /* 1.0.2-beta15: RADIO opens the CarPlay / Android Auto home screen; with this marker it stays the
     * car's radio (not diverted). */
    public static final String RADIO_KEY_CAR = "/mnt/app/root/mibflow_radio_key_car.on";
    public static boolean radioKeyHome() { return !on(RADIO_KEY_CAR); }
}
