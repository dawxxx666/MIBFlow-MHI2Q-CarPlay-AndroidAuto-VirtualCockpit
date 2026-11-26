package com.mibflow;
import java.io.File;
import java.lang.reflect.Field;
/* 1.0.1 host test: MapPreference (remembered Quick Menu MAPA VC choice). */
public class MapPrefT {
    static int bad;
    static void chk(String n, boolean ok) { System.out.println((ok ? "PASS " : "FAIL ") + n); if (!ok) bad++; }
    static boolean waitFor(File f, boolean exists) throws Exception {
        for (int i = 0; i < 60; i++) { if (f.exists() == exists) return true; Thread.sleep(100); }
        return f.exists() == exists;
    }
    public static void main(String[] a) throws Exception {
        File dir = File.createTempFile("mappref", "");
        dir.delete(); dir.mkdirs();
        File f = new File(dir, "mibflow_map_audi.on");
        Field p = MapPreference.class.getDeclaredField("path"); p.setAccessible(true);
        p.set(null, f.getPath());

        chk("default is phone map", !MapPreference.loadAudi());
        /* a session starting right after the press (before the 300 ms write) sees the choice */
        MapPreference.save(true);
        chk("immediate reconnect sees AUDI before it is on disk", MapPreference.loadAudi() && !f.exists());
        waitFor(f, true);
        MapPreference.save(true);
        chk("AUDI saved in the background", waitFor(f, true) && MapPreference.loadAudi());
        MapPreference.save(false);
        chk("PHONE saved (marker removed)", waitFor(f, false) && !MapPreference.loadAudi());

        /* quick toggles collapse: the last value wins */
        for (int i = 0; i < 7; i++) MapPreference.save(i % 2 == 0);   /* ends on true */
        chk("quick toggles: last value (AUDI) wins", waitFor(f, true));
        Thread.sleep(800);
        chk("quick toggles: stays AUDI", f.exists());

        /* writer thread ends when idle and a later save starts a new one */
        Thread.sleep(2600);
        MapPreference.save(false);
        chk("save after idle still works", waitFor(f, false));

        /* unwritable place: save must not throw, the choice simply is not stored */
        p.set(null, new File(new File(dir, "no_such_dir"), "x.on").getPath());
        boolean threw = false;
        try { MapPreference.save(true); } catch (Throwable t) { threw = true; }
        chk("failed write does not throw", !threw);
        chk("failed write: direct write reports false", !MapPreference.write(true));
        Field ch = MapPreference.class.getDeclaredField("chosen"); ch.setAccessible(true);
        ch.setInt(null, 0);   /* new HMI process: only the disk counts */
        chk("unreadable/absent marker = phone map", !MapPreference.loadAudi());

        f.delete(); dir.delete();
        System.out.println(bad == 0 ? "MapPref: OK" : "MapPref: FAIL " + bad);
        System.exit(bad == 0 ? 0 : 1);
    }
}
