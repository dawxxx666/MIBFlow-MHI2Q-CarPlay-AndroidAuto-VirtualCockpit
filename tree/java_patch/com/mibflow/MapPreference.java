package com.mibflow;

import java.io.File;
import java.io.FileOutputStream;

import com.luka.carplay.framework.Log;

/**
 * MIBFlow 1.0.1: the driver's last Quick Menu choice "MAPA VC: TELEFON / AUDI" survives a
 * phone disconnect and an MMI restart (before, every new session started on the phone map).
 *
 * Stored as a marker file: present = AUDI, absent = TELEFON (also the default and what a
 * failed read gives). Creating or deleting an empty file is atomic on its own, so a power
 * loss leaves either the old or the new choice, never a broken file.
 *
 * The file is written by one background thread so the steering-wheel roller and the HMI
 * never wait for flash. Quick toggles collapse into one write of the last value. A failed
 * write is only logged: the map switch itself has already happened.
 * Shared by CarPlay and Android Auto. Uninstall removes the marker.
 */
public final class MapPreference {
    private static final String TAG = "MIBFlowMap";
    static String path = "/mnt/app/root/mibflow_map_audi.on";

    private static final Object LOCK = new Object();
    private static boolean pending;        /* a value is waiting to be written */
    private static boolean pendingAudi;
    private static Thread writer;
    /* The last choice made in this HMI process (audit F-beta3-06): a session that starts
     * before the background write finished still gets it.  0 = none, 1 = phone, 2 = Audi. */
    private static volatile int chosen;

    private MapPreference() { }

    /** The stored choice: true = Audi map. Never throws. */
    public static boolean loadAudi() {
        int c = chosen;
        if (c != 0) return c == 2;
        try {
            return new File(path).exists();
        } catch (Throwable t) {
            Log.w(TAG, "map choice not read: " + t);
            return false;
        }
    }

    /** Remember the choice; returns at once, the write happens in the background. */
    public static void save(boolean audi) {
        chosen = audi ? 2 : 1;
        synchronized (LOCK) {
            pendingAudi = audi;
            pending = true;
            if (writer == null || !writer.isAlive()) {
                try {
                    Thread w = new Thread(new Runnable() { public void run() { writeLoop(); } },
                                          "mibflow-map-pref");
                    w.setDaemon(true);
                    w.start();
                    writer = w;
                } catch (Throwable t) {
                    writer = null;
                    Log.w(TAG, "map choice writer not started: " + t);
                    return;
                }
            }
            LOCK.notifyAll();
        }
    }

    private static void writeLoop() {
        while (true) {
            boolean audi;
            synchronized (LOCK) {
                long until = System.currentTimeMillis() + 2000;
                while (!pending) {
                    long left = until - System.currentTimeMillis();
                    if (left <= 0) { writer = null; return; }   /* idle: let the thread end */
                    try { LOCK.wait(left); } catch (InterruptedException e) { /* keep going */ }
                }
                audi = pendingAudi;
                pending = false;
            }
            /* a short pause collapses quick toggles into one write of the last value */
            try { Thread.sleep(300); } catch (InterruptedException e) { /* write now */ }
            synchronized (LOCK) {
                if (pending) continue;   /* a newer value arrived: write that one instead */
            }
            write(audi);
        }
    }

    /* Push the change to flash now, so switching the car off right after the press keeps it.
     * Runs on the writer thread only; a missing or slow sync never blocks the HMI. */
    private static void syncFlash() {
        if (!path.startsWith("/mnt/")) return;   /* host tests */
        try {
            Process p = Runtime.getRuntime().exec(new String[]{"/bin/sh", "-c", "sync"});
            p.waitFor();
        } catch (Throwable t) {
            Log.w(TAG, "sync after map choice failed: " + t);
        }
    }

    static boolean write(boolean audi) {
        File f = new File(path);
        try {
            if (audi) {
                if (!f.exists()) {
                    FileOutputStream o = new FileOutputStream(f);
                    o.close();
                }
            } else if (f.exists() && !f.delete()) {
                throw new java.io.IOException("delete failed");
            }
            syncFlash();
            Log.w(TAG, "MAP_CHOICE saved=" + (audi ? "AUDI" : "PHONE"));
            return true;
        } catch (Throwable t) {
            Log.w(TAG, "map choice not saved (" + (audi ? "AUDI" : "PHONE") + "): " + t);
            return false;
        }
    }
}
