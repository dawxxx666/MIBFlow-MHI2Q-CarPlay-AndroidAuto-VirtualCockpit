package com.mibflow;

import java.io.File;
import java.io.FileOutputStream;
import java.io.PrintStream;

/** MIBFlow 1.3.3: persistent copy of the Java log on /mnt/app (survives an MMI freeze/reboot).
 *  /mnt/app/root/mibflow_logs/java.log (+ .1), previous MMI boot kept as java_prev_boot.log (+ .1).
 *  ~0.5 MB/h while driving, capped at 2 x 512 KB per boot. Never blocks or throws into callers. */
public final class FlightLog {
    private static final String DIR = "/mnt/app/root/mibflow_logs";
    private static final String CUR = DIR + "/java.log";
    private static final String OLD = DIR + "/java.log.1";
    private static final String PREV = DIR + "/java_prev_boot.log";
    private static final String PREV1 = DIR + "/java_prev_boot.log.1";
    private static final long MAX = 524288L;
    private static final Object LOCK = new Object();
    private static PrintStream out;
    private static long bytes;
    private static long retryAt;
    private static boolean bootRotated;

    private FlightLog() { }

    public static void write(String s) {
        if (s == null) return;
        synchronized (LOCK) {
            try {
                if (out == null) {
                    long now = System.currentTimeMillis();
                    if (now < retryAt) return;
                    retryAt = now + 15000L;
                    open();
                    if (out == null) return;
                }
                long n = s.length() + 1;
                if (bytes + n > MAX) {
                    out.close();
                    out = null;
                    new File(OLD).delete();
                    new File(CUR).renameTo(new File(OLD));
                    bytes = 0L;
                    open();
                    if (out == null) return;
                }
                out.println(s);
                bytes += n;
            } catch (Throwable t) {
                try { if (out != null) out.close(); } catch (Throwable u) { }
                out = null;
            }
        }
    }

    private static void open() {
        try {
            File d = new File(DIR);
            if (!d.isDirectory()) d.mkdirs();
            File c = new File(CUR);
            if (!bootRotated) {
                bootRotated = true;
                new File(PREV).delete();
                new File(PREV1).delete();
                new File(OLD).renameTo(new File(PREV1));
                c.renameTo(new File(PREV));
            }
            out = new PrintStream(new FileOutputStream(CUR, true), true);
            bytes = c.exists() ? c.length() : 0L;
        } catch (Throwable t) {
            out = null;
        }
    }
}
