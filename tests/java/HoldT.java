package com.mibflow;
import java.lang.reflect.*;
import com.luka.carplay.rgd.RendererServer;
import com.luka.carplay.cluster.ClusterLayerController;
/* 2.6.3 host test: arrows-plane hold after a Quick Menu close, including the REAL opacity that
 * ClusterLayerController writes to a fake display manager.  Needs the stock lsd jar on the classpath. */
public class HoldT {
    static int bad;
    static volatile int op98 = -2, op101 = -2, op102 = -2;
    static void chk(String n, boolean got, boolean want){ System.out.println((got==want?"PASS ":"FAIL ")+n); if(got!=want) bad++; }
    static void set(Class c, String f, Object v) throws Exception { Field x=c.getDeclaredField(f); x.setAccessible(true); x.set(null,v); }
    static int geti(Class c, String f) throws Exception { Field x=c.getDeclaredField(f); x.setAccessible(true); return x.getInt(null); }
    static void ready() throws Exception { set(RendererServer.class,"mibflowReadySeq",new Integer(geti(RendererServer.class,"mibflowReadySeq")+1)); QuickMenu.onRendererFrameReady(); ClusterLayerController.reapply(); }
    static int clear() throws Exception { int s=geti(RendererServer.class,"mibflowReadySeq"); set(RendererServer.class,"mibflowClearSeq",new Integer(s)); return s; }
    public static void main(String[] a) throws Exception {
        Method st=QuickMenu.class.getDeclaredMethod("startArrowsHold",new Class[]{int.class}); st.setAccessible(true);
        /* fake display manager: remember the last opacity written to plane 98 */
        Class dmI=Class.forName("de.audi.tghu.fwhmi.IDisplayManagerKombiControl");
        Object dm=Proxy.newProxyInstance(HoldT.class.getClassLoader(), new Class[]{dmI}, new InvocationHandler(){
            public Object invoke(Object p, Method m, Object[] g){
                if (m.getName().equals("setOpacity") && g!=null && g.length>=3 && ((Integer)g[0]).intValue()==98) op98=((Integer)g[2]).intValue();
                if (m.getName().equals("setOpacity") && g!=null && g.length>=3 && ((Integer)g[0]).intValue()==101) op101=((Integer)g[2]).intValue();
                if (m.getName().equals("setOpacity") && g!=null && g.length>=3 && ((Integer)g[0]).intValue()==102) op102=((Integer)g[2]).intValue();
                Class r=m.getReturnType();
                if (r==boolean.class) return Boolean.FALSE; if (r==int.class) return new Integer(0); if (r==long.class) return new Long(0);
                return null; }});
        Class alt=Class.forName("com.luka.carplay.core.AltScreenModule");
        set(alt,"connected",Boolean.TRUE); set(alt,"navActive",Boolean.TRUE);
        Class clc=ClusterLayerController.class;
        set(clc,"lastDm",dm); set(clc,"lastTerminal",new Integer(1)); set(clc,"haveLayout",Boolean.TRUE);
        set(clc,"haveVcVisibility",Boolean.TRUE); set(clc,"vcVisible",Boolean.TRUE);
        ClusterLayerController.reapply();
        chk("baseline: arrows plane 98 visible during guidance (opacity "+op98+")", op98==100, true);

        /* 1. normal close: hidden until the renderer's new frame */
        st.invoke(null,new Object[]{new Integer(clear())}); ClusterLayerController.reapply();
        chk("after close: plane 98 transparent", op98==0, true);
        ready();
        chk("new maneuver frame: plane 98 visible again", op98==100, true);

        /* 2. renderer late by more than 600 ms: time alone must not show the stale menu picture */
        st.invoke(null,new Object[]{new Integer(clear())}); ClusterLayerController.reapply();
        Thread.sleep(900); ClusterLayerController.reapply();
        chk("900 ms without a frame: plane 98 STILL transparent", op98==0 && QuickMenu.arrowsHeldAfterClose(), true);
        ready();
        chk("late frame after 900 ms: plane 98 visible", op98==100, true);

        /* 3. frame arrives exactly while the menu is closing (after the off packet, before the hold is armed) */
        int seq=clear();
        set(RendererServer.class,"mibflowReadySeq",new Integer(seq+1)); QuickMenu.onRendererFrameReady();   /* event sees no hold yet */
        st.invoke(null,new Object[]{new Integer(seq)}); ClusterLayerController.reapply();
        chk("frame during the close: no hold, no black field (opacity "+op98+")", op98==100 && !QuickMenu.arrowsHeldAfterClose(), true);

        /* 4. a stale frame from BEFORE the off packet does not end the hold */
        st.invoke(null,new Object[]{new Integer(clear())}); QuickMenu.onRendererFrameReady(); ClusterLayerController.reapply();
        chk("no newer frame: callback alone does not release", op98==0, true);

        /* 6. 2.6.6: menu open WITH a guidance frame keeps the black backing; without a frame it is hidden as before */
        QuickMenu.onSessionStop(); ClusterLayerController.reapply();
        chk("setup: backing visible under guidance (101="+op101+" 102="+op102+")", Math.max(op101,op102)>0, true);
        Field stF=QuickMenu.class.getDeclaredField("state"); stF.setAccessible(true);
        Field kbF=QuickMenu.class.getDeclaredField("keepBacking"); kbF.setAccessible(true);
        stF.setInt(null,2); kbF.setBoolean(null,true);
        int b101=op101, b102=op102; ClusterLayerController.reapply();
        chk("menu open + frame: backing NOT hidden", op101==b101 && op102==b102 && Math.max(op101,op102)>0, true);
        kbF.setBoolean(null,false); ClusterLayerController.reapply();
        chk("menu open, no frame: backings hidden as before", op101==0 && op102==0, true);
        stF.setInt(null,0); ClusterLayerController.reapply();
        chk("menu closed: keepBacking default false after close", QuickMenu.keepBackingUnderMenu(), false);

        /* 5. session stop releases */
        QuickMenu.onSessionStop();
        chk("session stop releases the hold", QuickMenu.arrowsHeldAfterClose(), false);
        System.exit(bad);
    }
}
