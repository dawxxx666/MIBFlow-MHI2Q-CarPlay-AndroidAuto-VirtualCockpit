package com.luka.carplay.telephony;
import java.io.File;
import java.lang.reflect.*;
import com.luka.carplay.bus.CarplayBus;
import de.audi.atip.interapp.combi.bap.phone.CombiBAPServicePhone;
/* 1.0.1 host test: the VC "!" for CarPlay missed calls shows only calls missed during the
 * current connection (GatedPhoneService baseline), and still clears on an answered call. */
public class MissedT {
    static int bad;
    static volatile int lastCalls = -1;
    static void chk(String n, boolean ok) { System.out.println((ok ? "PASS " : "FAIL ") + n); if (!ok) bad++; }
    /* recents newest first: "m" missed, "a" answered, "d" dialed, each with a phone-clock ts */
    static CarplayBus.Data list(Object[] e) throws Exception {
        StringBuilder b = new StringBuilder();
        b.append("r.n:i:").append(e.length / 2).append('\n').append("f.n:i:0\n");
        for (int i = 0; i < e.length / 2; i++) {
            String k = (String) e[2 * i];
            int type = k.equals("m") ? 3 : k.equals("a") ? 1 : 2;
            b.append("r.").append(i).append(".type:i:").append(type).append('\n');
            b.append("r.").append(i).append(".ts:l:").append(e[2 * i + 1]).append('\n');
            b.append("r.").append(i).append(".a:s:+48500100").append(i).append('\n');
            b.append("r.").append(i).append(".b:s:Kontakt ").append(i).append('\n');
        }
        byte[] p = b.toString().getBytes("UTF-8");
        return CarplayBus.parseText(p, p.length);
    }
    static Method setLists;
    static Field gated, missedCalls;
    static int send(GatedPhoneService s, Object[] e) throws Exception {
        setLists.invoke(s, new Object[]{list(e)});
        return missedCalls.getInt(s);
    }
    public static void main(String[] a) throws Exception {
        File dir = File.createTempFile("missed", ""); dir.delete(); dir.mkdirs();
        GatedPhoneService.MISSED_RESET_FILE = new File(dir, "reset_ts").getPath();
        CombiBAPServicePhone real = (CombiBAPServicePhone) Proxy.newProxyInstance(MissedT.class.getClassLoader(),
            new Class[]{CombiBAPServicePhone.class}, new InvocationHandler() {
                public Object invoke(Object p, Method m, Object[] g) {
                    if (m.getName().equals("updateMissedCallIndication")) lastCalls = ((Integer) g[0]).intValue();
                    Class r = m.getReturnType();
                    if (r == boolean.class) return Boolean.FALSE;
                    if (r == int.class) return new Integer(0);
                    if (r == long.class) return new Long(0);
                    return null;
                }
            });
        setLists = GatedPhoneService.class.getDeclaredMethod("setLists", new Class[]{CarplayBus.Data.class});
        setLists.setAccessible(true);
        gated = GatedPhoneService.class.getDeclaredField("gated"); gated.setAccessible(true);
        missedCalls = GatedPhoneService.class.getDeclaredField("missedCalls"); missedCalls.setAccessible(true);

        GatedPhoneService s = new GatedPhoneService(real);
        chk("empty list does not use up the baseline", send(s, new Object[]{}) == 0);
        chk("old missed call at connect is not shown", send(s, new Object[]{"m", "100", "a", "50"}) == 0);
        gated.setBoolean(s, true);
        chk("call missed while connected -> !", send(s, new Object[]{"m", "200", "m", "100", "a", "50"}) == 1);
        chk("VC got the count 1", lastCalls == 1);
        chk("answered call clears !", send(s, new Object[]{"a", "300", "m", "200", "m", "100"}) == 0);
        chk("VC got the count 0", lastCalls == 0);
        chk("next missed call -> ! again", send(s, new Object[]{"m", "400", "a", "300", "m", "200"}) == 1);
        chk("two missed in a row -> 2", send(s, new Object[]{"m", "450", "m", "400", "a", "300"}) == 2);

        /* CarPlay session ends (cluster phone tab back to stock) -> next connection: seen */
        s.updateFsgSetup(null);
        chk("gate off", !gated.getBoolean(s));
        chk("next connection: missed calls of the last drive are not shown",
            send(s, new Object[]{"m", "450", "m", "400", "a", "300"}) == 0);
        gated.setBoolean(s, true);
        chk("new call missed on this drive -> !", send(s, new Object[]{"m", "500", "m", "450", "m", "400"}) == 1);

        /* MMI restart (new service object) with the phone still in the car: baseline again */
        GatedPhoneService s2 = new GatedPhoneService(real);
        chk("after MMI restart: old missed call not shown", send(s2, new Object[]{"m", "500", "m", "450"}) == 0);
        gated.setBoolean(s2, true);
        chk("after MMI restart: new missed call shown", send(s2, new Object[]{"m", "600", "m", "500"}) == 1);
        chk("baseline saved to the reset file", new File(GatedPhoneService.MISSED_RESET_FILE).exists());

        new File(GatedPhoneService.MISSED_RESET_FILE).delete(); dir.delete();
        System.out.println(bad == 0 ? "Missed: OK" : "Missed: FAIL " + bad);
        System.exit(bad == 0 ? 0 : 1);
    }
}
