/*
 * MIBFlow 2.1.0: GEM / installer requests for LuKa's MMI CarPlay settings that MIBFlow also
 * offers elsewhere (map position on the cluster, "when far"; 2.1.1: cards Hidden/Shown).  GEM and the one-time 2.1
 * defaults append "key=value" lines to /mnt/app/root/mibflow_settings.req; Java applies them
 * through the same setters the MMI menu uses (stored, UI updated, sent to the hook) and then
 * removes the file through run.sh (it remounts /mnt/app read-write).  Polled by the VcStatus
 * heartbeat thread every 2 s.  A file that cannot be removed is applied only once per boot.
 */
package com.mibflow;

import com.luka.carplay.connectivity.CarPlaySettingsUi;
import com.luka.carplay.framework.Log;

import java.io.BufferedReader;
import java.io.File;
import java.io.FileReader;

public final class SettingsRequest {
    private static final String TAG = "MIBFlowSettings";
    static String path = "/mnt/app/root/mibflow_settings.req";   /* not final: host harness */
    private static String applied = "";

    private SettingsRequest() { }

    /** Returns the number of settings applied (0 = nothing to do). Never throws. */
    public static int poll() {
        try {
            File f = new File(path);
            if (!f.exists()) { applied = ""; return 0; }
            String text = read(f);
            if (text.equals(applied)) return 0;
            applied = text;
            int n = 0, layout = -1, far = -1, url = -1, keys = -1, maps = -1, rgi = -1, upmix = -1, spatial = -1;
            int start = 0;
            while (start < text.length()) {
                int end = text.indexOf('\n', start);
                if (end < 0) end = text.length();
                String line = text.substring(start, end).trim();
                start = end + 1;
                int eq = line.indexOf('=');
                if (eq <= 0) continue;
                String k = line.substring(0, eq).trim(), v = line.substring(eq + 1).trim();
                int iv;
                try { iv = Integer.parseInt(v); } catch (NumberFormatException e) { continue; }
                if ("alt_layout".equals(k) && iv >= 0 && iv <= 2) layout = iv;      /* last one wins */
                else if ("rgi_far".equals(k) && (iv == 0 || iv == 1)) far = iv;
                else if ("alt_url".equals(k) && (iv == 0 || iv == 1)) url = iv;
                else if ("console_keys".equals(k) && (iv == 0 || iv == 1)) keys = iv;   /* 1.0.2-beta12: GEM */
                /* 1.0.2-beta12: everything in MMI > CarPlay settings is also in GEM */
                else if ("altscreen".equals(k) && (iv == 0 || iv == 1)) maps = iv;
                else if ("rgi".equals(k) && (iv == 0 || iv == 1)) rgi = iv;
                else if ("upmix".equals(k) && iv >= 0 && iv <= 2) upmix = iv;
                else if ("spatial".equals(k) && (iv == 0 || iv == 1)) spatial = iv;
            }
            if (layout >= 0) {
                CarPlaySettingsUi.selectAltLayout(layout);
                CarPlaySettingsUi.showAltLayout(layout);
                n++;
            }
            if (far >= 0) {
                CarPlaySettingsUi.selectRgiFar(far);
                CarPlaySettingsUi.showRgiFar(far);
                n++;
            }
            if (url >= 0) {
                CarPlaySettingsUi.selectAltUrl(url);
                CarPlaySettingsUi.showAltUrl(url);
                n++;
            }
            if (keys >= 0) {
                CarPlaySettingsUi.selectConsoleKeys(keys);
                CarPlaySettingsUi.showConsoleKeys(keys);
                n++;
            }
            if (maps >= 0) {
                CarPlaySettingsUi.selectAltScreen(maps);
                CarPlaySettingsUi.showAltScreen(maps);
                n++;
            }
            if (rgi >= 0) {
                CarPlaySettingsUi.selectRgiEnabled(rgi, "gem");
                CarPlaySettingsUi.showRgiEnabled(rgi);
                n++;
            }
            if (upmix >= 0) {
                CarPlaySettingsUi.selectChoice(upmix);
                CarPlaySettingsUi.showUpmixChoice(upmix);
                n++;
            }
            if (spatial >= 0) {
                CarPlaySettingsUi.selectSpatial(spatial);
                CarPlaySettingsUi.showSpatial(spatial);
                n++;
            }
            Log.w(TAG, "applied request: alt_layout=" + layout + " rgi_far=" + far + " alt_url=" + url + " console_keys=" + keys
                + " altscreen=" + maps + " rgi=" + rgi + " upmix=" + upmix + " spatial=" + spatial);
            MenuActions.runAction("settings_req_done");
            return n;
        } catch (Throwable t) {
            Log.w(TAG, "request failed: " + t);
            return 0;
        }
    }

    private static String read(File f) throws java.io.IOException {
        BufferedReader r = new BufferedReader(new FileReader(f));
        try {
            StringBuffer b = new StringBuffer();
            String line;
            while ((line = r.readLine()) != null) b.append(line).append('\n');
            return b.toString();
        } finally { r.close(); }
    }
}
