package com.luka.carplay.aa;
/** 1.0.2: the live VC skin decides Sport/Classic for Android Auto (Robcio2712: Sport -> Classic left the map in Sport). */
public class AaViewSkinT {
    static int fails;
    static void check(boolean c, String m) { System.out.println((c ? "PASS " : "FAIL ") + m); if (!c) fails++; }
    public static void main(String[] a) {
        String sport = "com.x.LayoutMIB2HighB9Sport", classic = "com.x.LayoutMIB2HighB9";
        check(AaClusterView.viewFor(false, sport, 0) == AaClusterView.CLASSIC, "stale Sport layout name, skin Classic -> classic");
        check(AaClusterView.viewFor(false, classic, 1) == AaClusterView.SPORT, "stale Classic layout name, skin Sport -> sport");
        check(AaClusterView.viewFor(true, sport, 0) == AaClusterView.FULL, "large map view stays full");
        check(AaClusterView.viewFor(false, sport, -1) == AaClusterView.SPORT, "skin unknown: layout name Sport");
        check(AaClusterView.viewFor(false, classic, -1) == AaClusterView.CLASSIC, "skin unknown: layout name Classic");
        check(AaClusterView.viewFor(false, null, -1) == AaClusterView.CLASSIC, "nothing known -> classic (as before)");
        System.out.println("AaViewSkinT: " + (fails == 0 ? "OK" : "FAIL"));
        System.exit(fails == 0 ? 0 : 1);
    }
}
