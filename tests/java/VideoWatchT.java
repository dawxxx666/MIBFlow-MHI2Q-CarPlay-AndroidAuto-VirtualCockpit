package com.mibflow;
/* 1.0.1 host test: VideoWatch (diagnostic: did any cluster map video arrive in the session?). */
public class VideoWatchT {
    static int bad;
    static void chk(String n, boolean ok) { System.out.println((ok ? "PASS " : "FAIL ") + n); if (!ok) bad++; }
    public static void main(String[] a) throws Exception {
        VideoWatch.WAIT_MS = 300L;
        java.io.File dir = java.io.File.createTempFile("vwatch", ""); dir.delete(); dir.mkdirs();
        java.lang.reflect.Field p = MapPreference.class.getDeclaredField("path"); p.setAccessible(true);
        p.set(null, new java.io.File(dir, "m.on").getPath());

        VideoWatch.rendererState(true);
        chk("no session: VIDEO_ON ignored", !VideoWatch.seenForTest());
        VideoWatch.sessionStart(1);
        chk("new session starts unseen", !VideoWatch.seenForTest());
        VideoWatch.rendererState(false);
        chk("VIDEO_OFF is not video", !VideoWatch.seenForTest());
        VideoWatch.rendererState(true);
        chk("VIDEO_ON marks the session", VideoWatch.seenForTest());
        VideoWatch.sessionStart(2);
        chk("next session starts unseen again", !VideoWatch.seenForTest());
        Thread.sleep(600);   /* the watch thread fires check(2) -> VIDEO_NONE line, must not throw */
        VideoWatch.sessionStop();
        VideoWatch.rendererState(true);
        chk("after stop: VIDEO_ON ignored", !VideoWatch.seenForTest());
        boolean threw = false;
        try { VideoWatch.check(5); VideoWatch.check(0); } catch (Throwable t) { threw = true; }
        chk("stale check does not throw", !threw);
        dir.delete();
        System.out.println(bad == 0 ? "VideoWatch: OK" : "VideoWatch: FAIL " + bad);
        System.exit(bad == 0 ? 0 : 1);
    }
}
