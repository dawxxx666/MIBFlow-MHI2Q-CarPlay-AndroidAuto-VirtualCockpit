/*
 * ConsoleKeyCarPlay - a tap on a console hard key jumps to CarPlay while it is connected.
 *
 * NAV/MAP (button model 116) opens the CarPlay map, MEDIA (114) Now Playing, TEL (118) the
 * phone and RADIO (119) the media app, through DSICarplay.requestUI and the stock
 * SWITCH_TO_TERMINAL_MODE flip that CarPlayDisclaimerSkip already uses for the TEL key.  The
 * HMI fires keyTyped on press (and never keyLongTyped for these keys), so the tap is diverted
 * there; keyPressed / keyReleased still reach stock.  The stock listener is wrapped on CarPlay
 * connect and restored on disconnect, so with CarPlay off the keys behave as standard.  The
 * feature is gated by the "Console Keys Open CarPlay" setting (default off).
 * Java 1.4 / Foundation 1.1.
 */
package com.luka.carplay.input;

import com.luka.carplay.core.CarPlayApp;
import com.luka.carplay.framework.Log;
import com.luka.carplay.telephony.CarPlayDisclaimerSkip;
import de.audi.atip.base.IFrameworkAccess;
import de.audi.atip.hmi.model.ButtonListener;
import de.audi.atip.hmi.model.ButtonModel;
import de.audi.atip.hmi.model.RgiButtonAccess;

public final class ConsoleKeyCarPlay {

    private static final String TAG = "ConsoleKey";

    // DSICarplay UI ids: HOME 1, PHONE 2, NAVIGATION 3, MEDIA 4, MEDIA_NOWPLAYING 5.
    private static final int UI_HOME = 1, UI_PHONE = 2, UI_NAVIGATION = 3, UI_MEDIA_NOWPLAYING = 5;
    private static final int RADIO = 3;                                         // index of the RADIO key

    private static final int[] MODEL  = { 116, 114, 118, 119 };                 // NAV, MEDIA, TEL, RADIO
    /* MIBFlow 1.0.2-beta15: RADIO opens the CarPlay home screen (MEDIA already opens Now Playing);
     * with GEM "RADIO: radio w aucie" (Features.radioKeyHome() false) RADIO stays the car's radio. */
    private static final int[] SCREEN = { UI_NAVIGATION, UI_MEDIA_NOWPLAYING, UI_PHONE, UI_HOME };

    /* 1.0.2-beta11 TEST (MIBFlow, GEM opt-in /mnt/app/root/mibflow_aa_console_keys.on): with Android Auto
     * there is no "open screen" request, only key codes.  Android Auto head-unit codes: MEDIA 65537,
     * NAVIGATION 65538, TEL 65540 (car test 2026-11-22: all three work).  1.0.2-beta15: RADIO sends
     * KEYCODE_HOME (3) = the Android Auto home screen (logged; if the phone ignores it, GEM "RADIO:
     * radio w aucie" keeps the car's radio). */
    private static final int[] AA_KEY = { 65538, 65537, 65540, 3 };
    private static final String[] NAME = { "NAV", "MEDIA", "TEL", "RADIO" };

    /** Supplied by CarplayDSILifecycleController; forwards to DSICarplay.requestUI. */
    public interface UiRequester { void open(int ui); }
    private static volatile UiRequester requester;

    private static final Object LOCK = new Object();
    private static final Wrapper[] installed = new Wrapper[MODEL.length];

    private ConsoleKeyCarPlay() {}

    public static void setUiRequester(UiRequester r) { requester = r; }

    /** The CarPlay setting, without a hard dependency on its class at load time. */
    static final class CarPlaySettingsUiAccess {
        static boolean consoleKeys() {
            try { return com.luka.carplay.connectivity.CarPlaySettingsUi.isConsoleKeysEnabled(); }
            catch (Throwable t) { return false; }
        }
    }

    public static void install(IFrameworkAccess fw) {
        if (fw == null) return;
        synchronized (LOCK) {
            for (int i = 0; i < MODEL.length; i++) {
                try {
                    Object model = fw.getHMIService().getModel(MODEL[i]);
                    if (!(model instanceof ButtonModel)) continue;
                    ButtonModel bm = (ButtonModel) model;
                    ButtonListener stock = RgiButtonAccess.getListener(bm);
                    if (stock instanceof Wrapper) { installed[i] = (Wrapper) stock; continue; }
                    Wrapper w = new Wrapper(stock, SCREEN[i], fw, i);
                    bm.setButtonListener(w);
                    installed[i] = w;
                } catch (Throwable t) { Log.w(TAG, "wrap " + MODEL[i] + " failed: " + t); }
            }
        }
    }

    /** 1.0.2-beta11: Android Auto session start/end (AaBridge); only with the GEM test option on. */
    public static void androidAutoSession(boolean start) {
        try {
            IFrameworkAccess fw = com.luka.carplay.connectivity.CarPlaySettingsUi.framework();
            if (fw == null) return;
            if (start) {
                if (com.mibflow.Features.aaConsoleKeys()) {
                    install(fw);
                    Log.i(TAG, "AA console keys test ON: NAV/MEDIA/TEL/RADIO send Android Auto key codes");
                }
            } else if (!CarPlayApp.isActive() && !CarPlaySettingsUiAccess.consoleKeys()) {
                /* 1.0.2-beta15: keep the wrappers while the CarPlay option is on - CarPlay installs them
                 * once (DSI start), so removing them here left CarPlay's keys dead after an Android Auto
                 * session until the option was toggled again (car test 2026-11-22).  The wrappers pass
                 * every key to stock when no phone session wants it. */
                uninstall(fw);
            }
        } catch (Throwable t) { Log.w(TAG, "AA console keys: " + t); }
    }

    public static void uninstall(IFrameworkAccess fw) {
        synchronized (LOCK) {
            for (int i = 0; i < MODEL.length; i++) {
                Wrapper w = installed[i];
                installed[i] = null;
                if (w == null || fw == null) continue;
                try {
                    Object model = fw.getHMIService().getModel(MODEL[i]);
                    if (model instanceof ButtonModel
                            && RgiButtonAccess.getListener((ButtonModel) model) == w) {
                        ((ButtonModel) model).setButtonListener(w.stock);
                    }
                } catch (Throwable t) { Log.w(TAG, "unwrap " + MODEL[i] + " failed: " + t); }
            }
        }
    }

    static final class Wrapper implements ButtonListener {
        final ButtonListener stock;
        final int screen;
        final IFrameworkAccess fw;
        final int index;

        Wrapper(ButtonListener stock, int screen, IFrameworkAccess fw, int index) {
            this.stock = stock; this.screen = screen; this.fw = fw; this.index = index;
        }

        public void keyPressed(int id, int key, int terminal)   { if (stock != null) stock.keyPressed(id, key, terminal); }
        public void keyReleased(int id, int key, int terminal)  { if (stock != null) stock.keyReleased(id, key, terminal); }
        public void keyLongTyped(int id, int key, int terminal) { if (stock != null) stock.keyLongTyped(id, key, terminal); }

        public void keyTyped(int id, int key, int terminal) {
            try {
                if (index == RADIO && !com.mibflow.Features.radioKeyHome()) {
                    /* 1.0.2-beta15: GEM "RADIO: radio w aucie" - the car's radio */
                } else if (terminal == 0 && CarPlayApp.isActive() && CarPlaySettingsUiAccess.consoleKeys()) {
                    UiRequester r = requester;
                    if (r != null) {
                        r.open(screen);
                        CarPlayDisclaimerSkip.press(fw, "console key");
                        Log.i(TAG, "CarPlay " + NAME[index] + " -> screen " + screen + " requested");
                        return;
                    }
                    /* 1.0.2-beta15 (audit): no CarPlay UI requester - the key keeps its factory function */
                    Log.w(TAG, "CarPlay " + NAME[index] + ": no CarPlay UI requester - factory key");
                } else if (terminal == 0 && CarPlayApp.isAndroidAutoActive() && com.mibflow.Features.aaConsoleKeys()) {
                    int code = AA_KEY[index];
                    boolean sent = de.audi.app.terminalmode.smartphone.androidauto2.AndroidAuto2DSIManager.mibflowPostKey(code);
                    CarPlayDisclaimerSkip.press(fw, "console key AA");
                    Log.i(TAG, "AA " + NAME[index] + " -> key code " + code + (sent ? " sent to the phone" : " NOT sent (no Android Auto manager)"));
                    if (sent) return;
                }
            } catch (Throwable t) { Log.w(TAG, "key divert failed: " + t); }
            if (stock != null) stock.keyTyped(id, key, terminal);
        }
    }
}
