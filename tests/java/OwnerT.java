package com.mibflow;
/** 2.7.2 audit F02: the Quick Menu restart needs a valid owner pid, else it is skipped. */
public final class OwnerT {
    static int fail = 0, pass = 0;
    static void ck(boolean c, String m) { if (c) { pass++; System.out.println("PASS " + m); } else { fail++; System.out.println("FAIL " + m); } }
    public static void main(String[] a) {
        ck(MenuActions.ownerPid(null) == null, "missing owner file -> no restart");
        ck(MenuActions.ownerPid("") == null, "empty owner -> no restart");
        ck(MenuActions.ownerPid("  \n") == null, "blank owner -> no restart");
        ck(MenuActions.ownerPid("12a4") == null, "garbage owner -> no restart");
        ck(MenuActions.ownerPid("-5") == null, "negative -> no restart");
        ck(MenuActions.ownerPid("1") == null, "pid 1 -> no restart");
        ck(MenuActions.ownerPid("99999999999") == null, "overflowing pid -> no restart");
        ck("2932742".equals(MenuActions.ownerPid("2932742\n")), "real gal pid accepted");
        System.out.println("OwnerT: " + pass + " PASS, " + fail + " FAIL");
        if (fail > 0) System.exit(1);
    }
}
