/*
 * MIBFlow 1.0 beta4 - Android Auto on the MAIN MMI screen: declared physical display size (the phone's DPI follows it).
 *
 * The 1024x480 resolution never changes, only the physical width/height AndroidAuto2DSIManager.startService() puts into
 * the ServiceConfiguration; a smaller declared size = bigger elements, a bigger one = smaller elements, like the CarPlay
 * size options.  One word in /mnt/app/root/aa_main_density_mm (202, 220, 240, 260, 280); no file / anything else =
 * the car's own numbers.  Read at every phone connect (GEM restarts the AA session after a change).
 * Profiles are the ones MIBFlow FIX7 (October) carried: 202x95, 220x103, 240x112, 260x122, 280x131 mm.
 *
 * Java 1.4.  GPL-3.0-or-later.
 */
package com.mibflow;

import java.io.BufferedReader;
import java.io.FileReader;

public final class AndroidAutoDensity {
    public static final String FILE = "/mnt/app/root/aa_main_density_mm";
    private static final int[] W = { 202, 220, 240, 260, 280 };
    private static final int[] H = {  95, 103, 112, 122, 131 };

    private AndroidAutoDensity() { }

    private static int profile() {
        BufferedReader r = null;
        try {
            r = new BufferedReader(new FileReader(FILE));
            String s = r.readLine();
            if (s == null) return -1;
            s = s.trim();
            for (int i = 0; i < W.length; i++) if (s.equals(String.valueOf(W[i]))) return i;
        } catch (Throwable t) {
            /* no file / unreadable: the car's own numbers */
        } finally {
            if (r != null) try { r.close(); } catch (Throwable ignored) { }
        }
        return -1;
    }

    /** Physical display width in mm for the ServiceConfiguration (n = the car's own value). */
    public static int width(int n) {
        int p = profile();
        return p < 0 ? n : W[p];
    }

    /** Physical display height in mm (n = the car's own value). */
    public static int height(int n) {
        int p = profile();
        return p < 0 ? n : H[p];
    }
}
