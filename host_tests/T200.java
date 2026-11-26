import java.lang.reflect.*; import java.util.*;
public class T200 { static int f=0,c=0; static void check(boolean b,String m){c++; if(!b){f++;System.out.println("  FAIL: "+m);} else System.out.println("  ok: "+m);}
 static Field fld(Class k,String n) throws Exception { Field x=k.getDeclaredField(n); x.setAccessible(true); return x; }
 static String rd(java.io.File f) throws Exception { return new String(java.nio.file.Files.readAllBytes(f.toPath())); }
 static long num(String r,String k){ int i=r.indexOf(k+"="); if(i<0) return -9; int e=r.indexOf('\n',i); try{ return Long.parseLong(r.substring(i+k.length()+1,e)); }catch(Exception x){ return -9; } }
 static Method m(Class k,String n,Class[] p) throws Exception { Method x=k.getDeclaredMethod(n,p); x.setAccessible(true); return x; }
 public static void main(String[] a) throws Exception {
  Class AS=Class.forName("com.luka.carplay.core.AltScreenModule"), SET=Class.forName("com.luka.carplay.connectivity.CarPlaySettingsUi");
  fld(SET,"currentAltScreen").setInt(null, ((Integer)fld(SET,"ALTSCREEN_ON").get(null)).intValue());
  fld(AS,"connected").setBoolean(null,true);
  Method rep=m(AS,"republish",new Class[0]); Field desired=fld(AS,"desiredCtx");
  rep.invoke(null,new Object[0]);
  check(desired.getInt(null)==81,"session, maps on cluster, no route -> ctx 81 (LuKa)");
  int sess=((Integer)AS.getMethod("mibflowSession",new Class[0]).invoke(null,new Object[0])).intValue();
  Method tog=AS.getMethod("mibflowToggleMap",new Class[]{int.class});
  check(Boolean.TRUE.equals(tog.invoke(null,new Object[]{new Integer(sess)})),"roller Phone->Audi accepted");
  check(desired.getInt(null)==74,"Audi map, no route -> stock ctx 74");
  check(Boolean.FALSE.equals(AS.getMethod("isConnected",new Class[0]).invoke(null,new Object[0])),"Audi map without route: stock owns the cluster (View button works)");
  fld(AS,"navActive").setBoolean(null,true); rep.invoke(null,new Object[0]);
  check(desired.getInt(null)==82,"Audi map + route -> LuKa ctx 82 (CarPlay arrows over Audi map)");
  check(Boolean.TRUE.equals(tog.invoke(null,new Object[]{new Integer(sess)})),"Audi->Phone accepted");
  check(desired.getInt(null)==80,"Phone map + route -> ctx 80");
  check(Boolean.FALSE.equals(tog.invoke(null,new Object[]{new Integer(sess+7)})),"stale session toggle rejected");
  // Quick Menu open defers context changes
  Class QM=Class.forName("com.mibflow.QuickMenu"); fld(QM,"state").setInt(null,2);
  fld(AS,"navActive").setBoolean(null,false); rep.invoke(null,new Object[0]);
  check(desired.getInt(null)==80,"Quick Menu open: context change deferred");
  fld(QM,"state").setInt(null,0); AS.getMethod("mibflowReconcile",new Class[0]).invoke(null,new Object[0]);
  check(desired.getInt(null)==81,"after menu close: deferred change applied");
  // BAPBridge: menu-close settle keeps custom graphics
  Field uf=sun.misc.Unsafe.class.getDeclaredField("theUnsafe"); uf.setAccessible(true); sun.misc.Unsafe U=(sun.misc.Unsafe)uf.get(null);
  Class BB=Class.forName("com.luka.carplay.rgd.BAPBridge"); Object bap=U.allocateInstance(BB);
  fld(BB,"csRef").set(bap,U.allocateInstance(FakeCS.class)); fld(BB,"rendererClient").set(bap,new FakeRS());
  Field crs=fld(BB,"customRendererStarted"); Method st=m(BB,"startCustomRenderer",new Class[0]);
  crs.setBoolean(bap,true); FakeRS.frame=false; fld(QM,"settleSession").setInt(null,sess); fld(QM,"settleUntil").setLong(null,System.currentTimeMillis()+1500);
  st.invoke(bap,new Object[0]);
  check(crs.getBoolean(bap),"just after Quick Menu close: renderer kept (no OEM arrow flash)");
  fld(QM,"settleUntil").setLong(null,0); st.invoke(bap,new Object[0]);
  check(!crs.getBoolean(bap),"later: real frame loss still recovers (LuKa path)");
  fld(QM,"state").setInt(null,2); crs.setBoolean(bap,false);
  check(Boolean.FALSE.equals(st.invoke(bap,new Object[0])),"Quick Menu open: guidance renderer not started");
  fld(QM,"state").setInt(null,0);
  // RendererServer guidance gate
  Class RS=Class.forName("com.luka.carplay.rgd.RendererServer");
  RS.getMethod("mibflowSetGuidanceAllowed",new Class[]{boolean.class}).invoke(null,new Object[]{Boolean.FALSE});
  Object rs=RS.newInstance(); Method sp=RS.getMethod("sendProgress",new Class[]{int.class,int.class,int.class});
  check(Boolean.TRUE.equals(sp.invoke(rs,new Object[]{new Integer(1),new Integer(1),new Integer(1)})),"menu owns plane 98: guidance packet swallowed (not queued)");
  RS.getMethod("mibflowSetGuidanceAllowed",new Class[]{boolean.class}).invoke(null,new Object[]{Boolean.TRUE});
  check(Boolean.FALSE.equals(sp.invoke(rs,new Object[]{new Integer(1),new Integer(1),new Integer(1)})),"guidance allowed: normal path (no renderer connected -> false)");
  // InputSurface
  Class IS=Class.forName("com.mibflow.InputSurface");
  IS.getMethod("reset",new Class[0]).invoke(null,new Object[0]);
  IS.getMethod("visibility",new Class[]{boolean.class}).invoke(null,new Object[]{Boolean.TRUE});
  check(Boolean.TRUE.equals(IS.getMethod("allowed",new Class[0]).invoke(null,new Object[0])),"BAP map visible -> roller gestures allowed");
  IS.getMethod("stock",new Class[]{int.class,int.class}).invoke(null,new Object[]{new Integer(20),new Integer(1)});
  check(Boolean.FALSE.equals(IS.getMethod("allowed",new Class[0]).invoke(null,new Object[0])),"VC left the map tab -> gestures refused");
  // Siri gate default OFF (no marker on this host)
  Class F=Class.forName("com.mibflow.Features");
  check(Boolean.FALSE.equals(F.getMethod("siriShortPress",new Class[0]).invoke(null,new Object[0])),"Siri short press OFF without GEM marker");
  // density
  Class D=Class.forName("com.mibflow.CarPlayDensity");
  check(((Integer)D.getMethod("width",new Class[]{int.class}).invoke(null,new Object[]{new Integer(188)})).intValue()==188,"density stock without GEM marker");
    { Class Q=Class.forName("com.mibflow.QuickMenu"); Class A=Class.forName("com.luka.carplay.core.AltScreenModule");
    int ss=((Integer)A.getMethod("mibflowSession",new Class[0]).invoke(null,new Object[0])).intValue();
    Method stl=Q.getMethod("settling",new Class[0]); Field u=fld(Q,"settleUntil"), se=fld(Q,"settleSession");
    long now=System.currentTimeMillis();
    se.setInt(null,ss); u.setLong(null,now+1000L);
    boolean act=((Boolean)A.getMethod("mibflowSessionActive",new Class[0]).invoke(null,new Object[0])).booleanValue();
    check(!act || Boolean.TRUE.equals(stl.invoke(null,new Object[0])),"settle window active for the closing session");
    se.setInt(null,ss+5); check(Boolean.FALSE.equals(stl.invoke(null,new Object[0])),"settle window ignored for another session");
    se.setInt(null,ss); u.setLong(null,now+60000L); check(Boolean.FALSE.equals(stl.invoke(null,new Object[0])),"settle window ignores a wall-clock step back");
    Q.getMethod("onSessionStop",new Class[0]).invoke(null,new Object[0]); check(u.getLong(null)==0L,"session stop clears the settle window"); }
  { // 2.0.8 fast guidance OFF experiment (GEM option)
    Class A=Class.forName("com.luka.carplay.core.AltScreenModule"), CL=Class.forName("com.luka.carplay.cluster.ClusterLayerController"),
          S=Class.forName("com.luka.carplay.connectivity.CarPlaySettingsUi"), FF=Class.forName("com.mibflow.Features");
    Field nav=fld(A,"navActive"), hold=fld(A,"navHidePending"), vis=fld(CL,"vcVisible"), fc=fld(FF,"fastOffCached"), fa=fld(FF,"fastOffCheckedAt"), rgi=fld(S,"currentRgiEnabled");
    int OFF=((Integer)fld(S,"RGI_ENABLED_OFF").get(null)).intValue(), ON=((Integer)fld(S,"RGI_ENABLED_ON").get(null)).intValue();
    fld(CL,"haveVcVisibility").setBoolean(null,true); vis.setBoolean(null,true);
    Method setNav=A.getMethod("setNavActive",new Class[]{boolean.class}), onSet=A.getMethod("onSettingsChanged",new Class[0]);
    // option OFF: LuKa behaviour unchanged (hold until Fct44)
    fc.setBoolean(null,false); fa.setLong(null,System.currentTimeMillis()); rgi.setInt(null,OFF); nav.setBoolean(null,true); hold.setBoolean(null,false);
    setNav.invoke(null,new Object[]{Boolean.FALSE});
    check(hold.getBoolean(null) && nav.getBoolean(null), "fast OFF option disabled: LuKa hold kept (unchanged behaviour)");
    // option ON + user OFF: no hold
    fc.setBoolean(null,true); fa.setLong(null,System.currentTimeMillis()); nav.setBoolean(null,true); hold.setBoolean(null,false);
    setNav.invoke(null,new Object[]{Boolean.FALSE});
    check(!hold.getBoolean(null) && !nav.getBoolean(null), "fast OFF option + user OFF: no Fct44 hold");
    // option ON, hold already pending -> settings change releases it
    nav.setBoolean(null,true); hold.setBoolean(null,true); onSet.invoke(null,new Object[0]);
    check(!hold.getBoolean(null) && !nav.getBoolean(null), "fast OFF option: a pending hold is released by the OFF setting");
    // option ON but guidance ON (natural route end) -> LuKa hold kept
    rgi.setInt(null,ON); nav.setBoolean(null,true); hold.setBoolean(null,false);
    setNav.invoke(null,new Object[]{Boolean.FALSE});
    check(hold.getBoolean(null), "fast OFF option does not touch a natural route end (guidance ON)");
    // layer writes: planes 98/101/102 -> 0 at once, recorded under the record lock
    final java.util.List w=new java.util.ArrayList();
    Class DMI=Class.forName("de.audi.tghu.fwhmi.IDisplayManagerKombiControl");
    Object dm=java.lang.reflect.Proxy.newProxyInstance(DMI.getClassLoader(), new Class[]{DMI}, new java.lang.reflect.InvocationHandler(){
        public Object invoke(Object p, Method mm, Object[] ar){ if(mm.getName().equals("setOpacity")) w.add(ar[0]+"="+ar[2]); Class rt=mm.getReturnType();
          if(rt==boolean.class) return Boolean.FALSE; if(rt==int.class) return new Integer(0); if(rt==long.class) return new Long(0); return null; }});
    rgi.setInt(null,OFF); fld(A,"connected").setBoolean(null,true); nav.setBoolean(null,true);
    CL.getMethod("bind",new Class[]{DMI,int.class}).invoke(null,new Object[]{dm,new Integer(1)});
    CL.getMethod("reapply",new Class[0]).invoke(null,new Object[0]);
    check(w.contains("98=0") && w.contains("101=0") && w.contains("102=0") && ((Integer)CL.getMethod("mibflowOpacity",new Class[]{int.class}).invoke(null,new Object[]{new Integer(98)})).intValue()==0,
          "fast OFF option: planes 98/101/102 written 0 at once (even while navActive is still true) "+w);
    fc.setBoolean(null,false); fa.setLong(null,0L); rgi.setInt(null,ON); }
  { // 2.0.9: GEM option re-applies at once (watcher)
    Class A=Class.forName("com.luka.carplay.core.AltScreenModule"), S=Class.forName("com.luka.carplay.connectivity.CarPlaySettingsUi"),
          FF=Class.forName("com.mibflow.Features"), VS=Class.forName("com.mibflow.VcStatus"), CL=Class.forName("com.luka.carplay.cluster.ClusterLayerController");
    fld(S,"currentRgiEnabled").setInt(null,((Integer)fld(S,"RGI_ENABLED_OFF").get(null)).intValue());
    fld(A,"currentCtx").setInt(null,81);
    // GEM option switched ON while a Fct44 hold is pending -> released by the watcher
    Field nav=fld(A,"navActive"), hold=fld(A,"navHidePending"), fc=fld(FF,"fastOffCached"), fa=fld(FF,"fastOffCheckedAt"), seen=fld(VS,"fastOffSeen");
    nav.setBoolean(null,true); hold.setBoolean(null,true); fc.setBoolean(null,false); fa.setLong(null,System.currentTimeMillis()); seen.setInt(null,-1);
    Method wf=m(VS,"watchFastOff",new Class[0]); wf.invoke(null,new Object[0]);
    check(hold.getBoolean(null), "watcher: option still OFF -> hold untouched");
    fc.setBoolean(null,true); fa.setLong(null,System.currentTimeMillis()); wf.invoke(null,new Object[0]);
    check(!hold.getBoolean(null) && !nav.getBoolean(null), "watcher: option switched ON while the frame hangs -> hold released at once");
    fc.setBoolean(null,false); fa.setLong(null,0L); fld(S,"currentRgiEnabled").setInt(null,((Integer)fld(S,"RGI_ENABLED_ON").get(null)).intValue()); }
  { // 2.1.0: 5-row red menu, map layout / when-far rows, settings requests, /tmp writer fallback
    Class MA=Class.forName("com.mibflow.MenuActions"), S=Class.forName("com.luka.carplay.connectivity.CarPlaySettingsUi"),
          SR=Class.forName("com.mibflow.SettingsRequest"), VS=Class.forName("com.mibflow.VcStatus"), A=Class.forName("com.luka.carplay.core.AltScreenModule");
    java.io.File mv=new java.io.File("/tmp/mibflow_maneuver_variant"); mv.delete();
    Method rowsM=MA.getMethod("menuRows",new Class[0]);
    check(((Integer)rowsM.invoke(null,new Object[0])).intValue()==3, "no red self-report -> 3-row menu (classic draws only 3)");
    java.io.FileOutputStream o=new java.io.FileOutputStream(mv); o.write("variant=red\npid=1\n".getBytes()); o.close();
    check(((Integer)rowsM.invoke(null,new Object[0])).intValue()==5, "red program running -> 5-row menu"); mv.delete();
    int sess2=((Integer)A.getMethod("mibflowSession",new Class[0]).invoke(null,new Object[0])).intValue();
    Method ap=MA.getMethod("apply",new Class[]{int.class,int.class});
    fld(S,"currentAltLayout").setInt(null,2);
    boolean ok3=((Boolean)ap.invoke(null,new Object[]{new Integer(3),new Integer(sess2)})).booleanValue();
    check(ok3 && fld(S,"currentAltLayout").getInt(null)==0, "row 3: layout right -> left (cycles)");
    ap.invoke(null,new Object[]{new Integer(3),new Integer(sess2)});
    check(fld(S,"currentAltLayout").getInt(null)==1, "row 3: layout left -> centre");
    fld(S,"currentRgiFar").setInt(null,0);
    boolean ok4=((Boolean)ap.invoke(null,new Object[]{new Integer(4),new Integer(sess2)})).booleanValue();
    check(ok4 && fld(S,"currentRgiFar").getInt(null)==1, "row 4: when far next turn -> road");
    // settings request file (GEM / 2.1 defaults): last value wins, applied once
    java.io.File rq=new java.io.File("/tmp/mibflow_settings_test.req"); fld(SR,"path").set(null,rq.getPath());
    o=new java.io.FileOutputStream(rq); o.write("alt_layout=0\nrgi_far=0\njunk\nalt_layout=2\n".getBytes()); o.close();
    int n=((Integer)SR.getMethod("poll",new Class[0]).invoke(null,new Object[0])).intValue();
    check(n==2 && fld(S,"currentAltLayout").getInt(null)==2 && fld(S,"currentRgiFar").getInt(null)==0, "settings request: applied, last value wins, junk ignored");
    fld(S,"currentAltLayout").setInt(null,1);
    n=((Integer)SR.getMethod("poll",new Class[0]).invoke(null,new Object[0])).intValue();
    check(n==0 && fld(S,"currentAltLayout").getInt(null)==1, "same request not re-applied (file could not be removed)");
    rq.delete();
    // /tmp writer: works where rename() fails (QNX /dev/shmem): target is a directory-less name?
    Method ws=VS.getMethod("writeStatus",new Class[]{String.class,String.class});
    java.io.File d=new java.io.File("/tmp/mf_ws_test"); d.mkdirs(); java.io.File tgt=new java.io.File(d,"st");
    java.io.File blocker=new java.io.File(d,"st.tmp"); blocker.mkdir();   /* tmp cannot be created -> direct write */
    ws.invoke(null,new Object[]{tgt.getPath(),"a=1\n"});
    check("a=1\n".equals(rd(tgt)), "status writer falls back to a direct write when tmp+rename is impossible");
    blocker.delete(); ws.invoke(null,new Object[]{tgt.getPath(),"a=2\n"});
    check("a=2\n".equals(rd(tgt)) && !new java.io.File(d,"st.tmp").exists(), "status writer: normal path leaves no tmp file");
    tgt.delete(); d.delete(); }
  { // 2.1.1: LuKa's alt_url is the only cards switch (Quick Menu row 2, GEM request); NAV-owner observer
    Class MA=Class.forName("com.mibflow.MenuActions"), S=Class.forName("com.luka.carplay.connectivity.CarPlaySettingsUi"),
          SR=Class.forName("com.mibflow.SettingsRequest"), VS=Class.forName("com.mibflow.VcStatus"), A=Class.forName("com.luka.carplay.core.AltScreenModule");
    Method ov=MA.getMethod("overlaysState",new Class[0]);
    int HIDE=((Integer)fld(S,"ALT_URL_MAP_WHEN_RGI").get(null)).intValue(), SHOW=((Integer)fld(S,"ALT_URL_CARDS_ALWAYS").get(null)).intValue();
    fld(S,"currentAltUrl").setInt(null,HIDE);
    check(((Integer)ov.invoke(null,new Object[0])).intValue()==0, "cards state follows LuKa alt_url: Ukryte -> 0");
    int sess3=((Integer)A.getMethod("mibflowSession",new Class[0]).invoke(null,new Object[0])).intValue();
    Method ap=MA.getMethod("apply",new Class[]{int.class,int.class});
    boolean ok2=((Boolean)ap.invoke(null,new Object[]{new Integer(2),new Integer(sess3)})).booleanValue();
    check(ok2 && fld(S,"currentAltUrl").getInt(null)==SHOW && ((Integer)ov.invoke(null,new Object[0])).intValue()==1,
          "Quick Menu row 2: Ukryte -> Widoczne through LuKa's setter (no run.sh, no surface file)");
    ok2=((Boolean)ap.invoke(null,new Object[]{new Integer(2),new Integer(sess3)})).booleanValue();
    check(ok2 && fld(S,"currentAltUrl").getInt(null)==HIDE, "Quick Menu row 2: Widoczne -> Ukryte");
    java.io.File rq=new java.io.File("/tmp/mibflow_settings_test.req"); fld(SR,"path").set(null,rq.getPath());
    java.io.FileOutputStream o=new java.io.FileOutputStream(rq); o.write("alt_url=1\nalt_url=7\nalt_url=0\nalt_url=1\n".getBytes()); o.close();
    int n=((Integer)SR.getMethod("poll",new Class[0]).invoke(null,new Object[0])).intValue();
    check(n==1 && fld(S,"currentAltUrl").getInt(null)==SHOW, "settings request alt_url: last valid value wins, out-of-range ignored");
    rq.delete();
    o=new java.io.FileOutputStream(rq); o.write("alt_url=0\n".getBytes()); o.close();
    SR.getMethod("poll",new Class[0]).invoke(null,new Object[0]);
    check(fld(S,"currentAltUrl").getInt(null)==HIDE, "installer migration request alt_url=0 -> Ukryte");
    rq.delete();
    Method nn=VS.getMethod("noteNavOwner",new Class[]{int.class,int.class});
    nn.invoke(null,new Object[]{new Integer(2),new Integer(0)});
    check(fld(VS,"navOwner").getInt(null)==2, "NAV-owner observer records the phone as owner");
    nn.invoke(null,new Object[]{new Integer(1),new Integer(0)});
    check(fld(VS,"navOwner").getInt(null)==1, "NAV-owner observer records the car as owner");
    Method wl=m(VS,"writeLocked",new Class[]{String.class});
    java.io.File js=new java.io.File("/tmp/mibflow_vc_java.status"); js.delete();
    wl.invoke(null,new Object[]{"x=1\n"});
    check(js.exists() && rd(js).indexOf("nav_owner=1 car")>=0, "VC Java status carries nav_owner");
    js.delete(); }
  { // 2.1.2: Quick Menu STRZALKI cycle, hold time, HUD v1/v2 markers, Audi zoom guard without nav
    Class F12=Class.forName("com.mibflow.Features"), MA=Class.forName("com.mibflow.MenuActions"), S=Class.forName("com.luka.carplay.connectivity.CarPlaySettingsUi"),
          AZ=Class.forName("com.mibflow.AudiZoom");
    String slow=(String)fld(F12,"MENU_HOLD_SLOW").get(null);
    check(((Long)F12.getMethod("holdMs",new Class[0]).invoke(null,new Object[0])).longValue()==350L || new java.io.File(slow).exists(), "Quick Menu hold 0.35 s by default");
    Method gs=MA.getMethod("guidanceState",new Class[0]);
    Method en=m(S,"selectRgiEnabled",new Class[]{int.class,String.class});
    en.invoke(null,new Object[]{new Integer(0),"t"});
    int st12=((Integer)gs.invoke(null,new Object[0])).intValue();
    int sess4=((Integer)Class.forName("com.luka.carplay.core.AltScreenModule").getMethod("mibflowSession",new Class[0]).invoke(null,new Object[0])).intValue();
    Method ap=MA.getMethod("apply",new Class[]{int.class,int.class});
    if (st12==1) {
      boolean ok=((Boolean)ap.invoke(null,new Object[]{new Integer(1),new Integer(sess4)})).booleanValue();
      check(ok && ((Integer)gs.invoke(null,new Object[0])).intValue()==0, "STRZALKI: OFF -> VC+HUD");
      ok=((Boolean)ap.invoke(null,new Object[]{new Integer(1),new Integer(sess4)})).booleanValue();
      int st13=((Integer)gs.invoke(null,new Object[0])).intValue();
      check(ok && st13==1, "STRZALKI (2.1.3): VC+HUD -> OFF, no HUD-only step in the Quick Menu (ok=" + ok + " state=" + st13 + ")");
    } else check(false, "guidance state after RGI off = " + st12);
    AZ.getMethod("takeover",new Class[0]).invoke(null,new Object[0]);
    AZ.getMethod("handBack",new Class[0]).invoke(null,new Object[0]);
    check(true, "Audi zoom guard is a no-op without the Audi navigation (no exception)"); }
  System.out.println("2.0 harness: "+c+" checks, "+f+" failures"); System.exit(f==0?0:1); } }
