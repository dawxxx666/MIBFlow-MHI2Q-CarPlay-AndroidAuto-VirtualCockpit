package com.luka.carplay.core;
import java.io.*;
import java.lang.reflect.*;
public class WatchT {
    static int bad;
    static void w(File f,String s) throws Exception { FileOutputStream o=new FileOutputStream(f); o.write(s.getBytes()); o.close(); }
    static void set(Class c, Object o, String n, long v) throws Exception { Field x=c.getDeclaredField(n); x.setAccessible(true); x.setLong(o,v); }
    static void chk(String n, boolean got, boolean want){ System.out.println((got==want?"PASS ":"FAIL ")+n); if(got!=want) bad++; }
    public static void main(String[] a) throws Exception {
        File f=File.createTempFile("live",".t"); System.setProperty("carplay.aa.liveFile", f.getPath());
        String me=new File("/proc/self").getCanonicalFile().getName();
        Class c=Class.forName("com.luka.carplay.core.AaRendererWatch");
        Constructor k=c.getDeclaredConstructor(new Class[]{int.class}); k.setAccessible(true);
        Object o=k.newInstance(new Object[]{new Integer(0)});
        Method m=c.getDeclaredMethod("videoLive",new Class[0]); m.setAccessible(true);
        w(f,"pid="+me+"\nseq=5\n"); chk("fresh seq", ((Boolean)m.invoke(o,new Object[0])).booleanValue(), true);
        f.setLastModified(1000L); // ancient mtime (wall clock jump) must not matter with seq
        chk("old mtime ignored when seq", ((Boolean)m.invoke(o,new Object[0])).booleanValue(), true);
        Thread.sleep(1700); chk("seq frozen -> dead", ((Boolean)m.invoke(o,new Object[0])).booleanValue(), false);
        w(f,"pid="+me+"\nseq=6\n"); chk("seq moves -> live", ((Boolean)m.invoke(o,new Object[0])).booleanValue(), true);
        w(f,"pid=999999\nseq=7\n"); chk("dead pid", ((Boolean)m.invoke(o,new Object[0])).booleanValue(), false);
        w(f,"pid="+me+"\n"); f.setLastModified(System.currentTimeMillis()); chk("no seq, fresh mtime (old renderer)", ((Boolean)m.invoke(o,new Object[0])).booleanValue(), true);
        f.setLastModified(1000L); chk("no seq, old mtime", ((Boolean)m.invoke(o,new Object[0])).booleanValue(), false);
        // 2.6.4 regressions (audit 13): age of the last seq change vs. a real clock jump between readings
        long T = System.currentTimeMillis();
        w(f,"pid="+me+"\nseq=50\n"); f.setLastModified(T);
        // frozen seq, previous reading just before, last change 61 s ago -> must stay DEAD (was wrongly revived)
        Object o2=k.newInstance(new Object[]{new Integer(0)}); m.invoke(o2,new Object[0]);
        set(c,o2,"lastNowMs",T-100L); set(c,o2,"seqChangedNs",T-61000L);
        chk("frozen seq 61 s, normal clock -> dead", ((Boolean)m.invoke(o2,new Object[0])).booleanValue(), false);
        // forward clock jump of an hour between two readings, age at the previous reading 0 -> still live, no new seq needed
        Object o3=k.newInstance(new Object[]{new Integer(0)}); m.invoke(o3,new Object[0]);
        long now3=System.currentTimeMillis();
        set(c,o3,"lastNowMs",now3-3600000L); set(c,o3,"seqChangedNs",now3-3600000L);
        chk("forward jump, age 0 kept -> live", ((Boolean)m.invoke(o3,new Object[0])).booleanValue(), true);
        // forward jump, but the heartbeat was already 5 s old at the previous reading -> must stay DEAD
        Object o4=k.newInstance(new Object[]{new Integer(0)}); m.invoke(o4,new Object[0]);
        long now4=System.currentTimeMillis();
        set(c,o4,"lastNowMs",now4-3600000L); set(c,o4,"seqChangedNs",now4-3600000L-5000L);
        chk("forward jump does not revive a frozen seq", ((Boolean)m.invoke(o4,new Object[0])).booleanValue(), false);
        // backward clock jump (RTC set back an hour): same two cases
        Object o5=k.newInstance(new Object[]{new Integer(0)}); m.invoke(o5,new Object[0]);
        long now5=System.currentTimeMillis();
        set(c,o5,"lastNowMs",now5+3600000L); set(c,o5,"seqChangedNs",now5+3600000L-100L);
        chk("backward jump, age 100 ms kept -> live", ((Boolean)m.invoke(o5,new Object[0])).booleanValue(), true);
        Object o6=k.newInstance(new Object[]{new Integer(0)}); m.invoke(o6,new Object[0]);
        long now6=System.currentTimeMillis();
        set(c,o6,"lastNowMs",now6+3600000L); set(c,o6,"seqChangedNs",now6+3600000L-5000L);
        chk("backward jump does not revive a frozen seq", ((Boolean)m.invoke(o6,new Object[0])).booleanValue(), false);
        // after a jump a NEW seq makes it live again
        w(f,"pid="+me+"\nseq=51\n");
        chk("new seq after the jump -> live", ((Boolean)m.invoke(o6,new Object[0])).booleanValue(), true);
        System.exit(bad);
    }
}
