package com.luka.carplay.core;

import java.io.File;
import java.io.FileInputStream;

/**
 * MIBFlow 2.4.0 (aa_port): liveness of the Android Auto cluster-video renderer
 * (altscreen_render_aa, from kamgurgul/mib2q-carplay). That renderer has no altctl
 * socket; it keeps /tmp/altscreen_render.live fresh (pid=...) while frames reach
 * the screen. This watcher turns the file into the same renderer state LuKa's
 * AltScreenModule gets from its own renderer: ready == video == live.
 * Started only for an Android Auto session; a stale file (old mtime or dead pid)
 * never counts, so a crashed renderer cannot pin the cluster context.
 */
final class AaRendererWatch implements Runnable {
    private static final String LIVE_FILE =
        System.getProperty("carplay.aa.liveFile", "/tmp/altscreen_render.live");
    private static final long POLL_MS = 250L;
    private static final long HEARTBEAT_MS = 1500L;
    private static final int MISS_DEBOUNCE = 4;

    private static final Object GATE = new Object();
    private static Thread thread;
    private static int generation;

    private final int gen;
    private final File liveFile = new File(LIVE_FILE);

    private AaRendererWatch(int gen) { this.gen = gen; }

    static void start() {
        synchronized (GATE) {
            generation++;
            if (thread != null) thread.interrupt();
            Thread t = new Thread(new AaRendererWatch(generation), "aa-renderer-watch");
            t.setDaemon(true);
            thread = t;
            t.start();
        }
    }

    static void stop() {
        synchronized (GATE) {
            generation++;
            if (thread != null) thread.interrupt();
            thread = null;
        }
    }

    public void run() {
        int lastEpoch = -1;
        boolean lastLive = false;
        int miss = MISS_DEBOUNCE;
        while (true) {
            synchronized (GATE) {
                if (gen != generation) return;
            }
            boolean raw = videoLive();
            boolean live;
            if (raw) { miss = 0; live = true; }
            else if (miss < MISS_DEBOUNCE) { miss++; live = lastLive; }
            else live = false;
            int epoch = AltScreenModule.currentRendererEpoch();
            if (epoch != 0 && (epoch != lastEpoch || live != lastLive)) {
                AltScreenModule.applyRendererState(epoch, live, live);
                lastEpoch = epoch;
                lastLive = live;
            }
            try { Thread.sleep(POLL_MS); }
            catch (InterruptedException e) { return; }
        }
    }

    /* 2.6.0: the renderer writes "pid=N\nseq=K\n" (K grows with every heartbeat). Freshness is judged by
     * the seq changing within HEARTBEAT_MS on the wall clock with a jump guard (see below). A file without seq (older renderer) falls
     * back to the file's mtime as before. */
    private long lastSeq = -1L;
    private long seqChangedNs;   /* milliseconds since 2.6.4 (name kept) */
    private long lastNowMs;
    private static final long CLOCK_JUMP_MS = 60000L;

    private boolean videoLive() {
        try {
            if (!liveFile.isFile()) { lastSeq = -1L; return false; }
            String[] kv = readLive(liveFile);
            int pid = kv == null ? -1 : (int) parseNum(kv[0]);
            if (pid <= 0) return false;
            long seq = kv[1] == null ? -1L : parseNum(kv[1]);
            boolean fresh;
            if (seq >= 0L) {
                /* 2.6.4: the car's J9 has no System.nanoTime (NoSuchMethodError in 2.6.3), so the wall clock
                 * is used. A clock JUMP is judged between two consecutive readings of this method (step < 0 or
                 * > CLOCK_JUMP_MS), never from the age of the last seq change: after a jump the age measured
                 * at the previous reading is kept (the clock step is dropped), so a frozen seq stays dead and
                 * only a NEW seq can make the renderer live again. */
                long now = System.currentTimeMillis();
                if (lastNowMs != 0L) {
                    long step = now - lastNowMs;
                    if (step < 0L || step > CLOCK_JUMP_MS) seqChangedNs = now - Math.max(0L, lastNowMs - seqChangedNs);
                }
                lastNowMs = now;
                if (seq != lastSeq) { lastSeq = seq; seqChangedNs = now; }
                long d = now - seqChangedNs;
                fresh = d <= HEARTBEAT_MS;
            } else {
                lastSeq = -1L;
                long modified = liveFile.lastModified();
                long age = System.currentTimeMillis() - modified;
                fresh = modified > 0L && age >= 0L && age <= HEARTBEAT_MS;
            }
            if (!fresh) return false;
            if (new File("/proc/" + pid).isDirectory()) return true;
            return !new File("/proc").isDirectory();
        } catch (Throwable t) {
            return false;
        }
    }

    private static long parseNum(String s) {
        try { return Long.parseLong(s); } catch (Throwable t) { return -1; }
    }

    /** { pid, seq-or-null } digits from the live file, or null. */
    private static String[] readLive(File f) {
        FileInputStream in = null;
        try {
            in = new FileInputStream(f);
            byte[] buf = new byte[96];
            int n = in.read(buf);
            if (n <= 0) return null;
            String s = new String(buf, 0, n);
            String pid = digitsAfter(s, "pid=");
            if (pid == null) return null;
            return new String[] { pid, digitsAfter(s, "seq=") };
        } catch (Throwable t) {
            return null;
        } finally {
            if (in != null) {
                try { in.close(); } catch (Throwable t) { /* best-effort */ }
            }
        }
    }

    private static String digitsAfter(String s, String key) {
        int i = s.indexOf(key);
        if (i < 0) return null;
        i += key.length();
        int end = i;
        while (end < s.length() && s.charAt(end) >= '0' && s.charAt(end) <= '9') end++;
        return end == i ? null : s.substring(i, end);
    }

    private static int readPid(File f) {
        FileInputStream in = null;
        try {
            in = new FileInputStream(f);
            byte[] buf = new byte[64];
            int n = in.read(buf);
            if (n <= 0) return -1;
            String s = new String(buf, 0, n);
            int i = s.indexOf("pid=");
            if (i < 0) return -1;
            i += 4;
            int end = i;
            while (end < s.length()) {
                char c = s.charAt(end);
                if (c < '0' || c > '9') break;
                end++;
            }
            if (end == i) return -1;
            return Integer.parseInt(s.substring(i, end));
        } catch (Throwable t) {
            return -1;
        } finally {
            if (in != null) {
                try { in.close(); } catch (Throwable t) { /* best-effort */ }
            }
        }
    }
}
