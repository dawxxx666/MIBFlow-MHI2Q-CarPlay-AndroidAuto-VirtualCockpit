package com.mibflow;

import java.io.File;

/** GEM "CarPlay - gestosc na glownym ekranie MMI": physical size advertised for the main screen. */
public final class CarPlayDensity {
    private static final int[][] PROFILES = new int[][] {
        {280, 131}, {260, 122}, {250, 117}, {240, 112}, {230, 108}, {220, 103}, {210, 98}, {202, 95}
    };

    private CarPlayDensity() { }

    private static int[] active() {
        for (int i = 0; i < PROFILES.length; i++) {
            try {
                if (new File("/mnt/app/root/carplay_density_" + PROFILES[i][0] + ".on").exists())
                    return PROFILES[i];
            } catch (Throwable t) { /* stock */ }
        }
        return null;
    }

    public static int width(int stock) { int[] p = active(); return p == null ? stock : p[0]; }

    public static int height(int stock) { int[] p = active(); return p == null ? stock : p[1]; }
}
