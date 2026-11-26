/*
 * Replaces the stock TerminalModeSDSHandler (byte-identical on MU1316, MU1329 and MU1003):
 * while a CarPlay phone is the active terminal-mode device, a short press of the wheel voice
 * key goes to Siri instead of the car's own voice control.
 *
 * Stock SDSHMIListener.handlePTTShort() starts the native speech dialog unless this handler
 * reports terminal-mode speech as active; only then does it hand the short press to
 * TerminalMode (notifyExternalSDSKeyListeners(1) -> SDSAppHandler).  Reporting speech as
 * active for every CarPlay connection routes the short press there: SDSAppHandler ends an
 * active Siri session or, with speech free, calls CarPlaySpeechRequestHandler.cancelPrewarm(),
 * which the patched handler turns into a Siri start.  The long press already went to Siri.
 * The only callers of isTerminalModeSpeechActive() are the three PTT branches of
 * SDSHMIListener; Android Auto and CarLife keep the stock answer.
 *
 * Copyright (c) 2026 LuKa (@LuKa_dev)
 */
package de.audi.app.sdsmanager.apps.terminalmode;

import de.audi.app.sdsmanager.common.Logger;
import de.audi.atip.interapp.terminalmode.DefaultTerminalModeUpdateListener;
import de.audi.atip.interapp.terminalmode.TerminalModeAppState;
import de.audi.atip.interapp.terminalmode.TerminalModeDevice;
import de.audi.atip.log.LogChannel;

public class TerminalModeSDSHandler extends DefaultTerminalModeUpdateListener implements ITerminalModeSDSHandler {
    private final LogChannel lc = Logger.getHMILog();
    private volatile boolean terminalModeDeviceActive = false;
    private volatile boolean terminalModeSpeechActive = false;
    private volatile boolean carPlayActive = false;
    private volatile boolean androidAutoActive = false;

    public void updateActiveDeviceState(TerminalModeDevice terminalmodedevice) {
        boolean flag = terminalmodedevice.isActive();
        this.lc.log(10000000, "TerminalModeSDSHandler#updateActiveDeviceState: terminal mode device active: %1!", flag);
        if (!flag) {
            this.terminalModeSpeechActive = false;
        }

        this.carPlayActive = flag
            && terminalmodedevice.getConnectionMethod() == TerminalModeDevice.CONN_METHOD_CARPLAY;
        this.androidAutoActive = flag
            && terminalmodedevice.getConnectionMethod() == TerminalModeDevice.CONN_METHOD_ANDROIDAUTO;
        this.terminalModeDeviceActive = flag;
        /* MIBFlow 1.0.2-beta7 diagnostics (forum 2026-11-20: for 1-2 min after AA starts the short
         * press still opened the Audi voice control): which device the voice key sees, and when. */
        try {
            com.luka.carplay.framework.Log.i("VoiceKey", "device active=" + flag + " method="
                + terminalmodedevice.getConnectionMethod() + " (1=CarPlay 2=AA) attached=" + terminalmodedevice.isAttached()
                + " enabled=" + terminalmodedevice.isTerminalModeEnabled());
        } catch (Throwable t) { /* diagnostics only */ }
    }

    public boolean isTerminalModeDeviceActive() {
        return this.terminalModeDeviceActive;
    }

    public void updateAppStates(TerminalModeAppState[] aterminalmodeappstate) {
        for (int i = 0; i < aterminalmodeappstate.length; i++) {
            TerminalModeAppState terminalmodeappstate = aterminalmodeappstate[i];
            if (terminalmodeappstate != null) {
                this.lc.log(10000000, "TerminalModeSDSHandler#updateAppStates: %1!", terminalmodeappstate.toString());
                if (terminalmodeappstate.getAppId() == 3 && terminalmodeappstate.isRunningOnDevice()) {
                    this.terminalModeSpeechActive = true;
                    return;
                }
            }
        }

        this.lc
            .log(10000000, "TerminalModeSDSHandler#updateAppStates: Currently no SDS running on terminal mode device!");
        this.terminalModeSpeechActive = false;
    }

    /** Stock: the phone's speech app is running.  Here also: any CarPlay connection, so the
     *  short voice-key press goes to Siri (see the class comment). */
    public boolean isTerminalModeSpeechActive() {
        /* MIBFlow: the short-press Siri route stays a GEM choice ("Krotki Voice uruchamia Siri").
         * 1.0.2: the same for Android Auto ("... Asystenta Google (AA)"); the patched
         * AndroidAuto2DSIManager turns the short press into the stock long-press path. */
        boolean r = this.terminalModeDeviceActive && (this.terminalModeSpeechActive
            || (this.carPlayActive && com.mibflow.Features.siriShortPress())
            || (this.androidAutoActive && com.mibflow.Features.aaAssistShortPress()));
        /* 1.0.2-beta7 (forum 2026-11-20): for 1-2 min after AA starts the short press still went to
         * the car's voice control.  The terminal-mode device update can lag behind the session that
         * MIBFlow already runs (CarPlayApp owner = Android Auto from ACTIVATING), so that session
         * also counts.  CarPlay sessions never match it; with the GEM option off nothing changes. */
        boolean viaSession = false;
        if (!r && com.mibflow.Features.aaAssistShortPress()) {
            try { viaSession = com.luka.carplay.core.CarPlayApp.isAndroidAutoActive(); } catch (Throwable t) { /* stock answer */ }
            r = viaSession;
        }
        if (viaSession) {
            try {
                com.luka.carplay.framework.Log.i("VoiceKey", "short press -> Google Assistant via the MIBFlow AA session (device update not in yet: deviceActive="
                    + this.terminalModeDeviceActive + " aa=" + this.androidAutoActive + ")");
            } catch (Throwable t) { /* diagnostics only */ }
        }
        if (!r && com.mibflow.Features.aaAssistShortPress()) {
            try {
                com.luka.carplay.framework.Log.i("VoiceKey", "short press -> car voice control: deviceActive="
                    + this.terminalModeDeviceActive + " aa=" + this.androidAutoActive + " carplay=" + this.carPlayActive);
            } catch (Throwable t) { /* diagnostics only */ }
        }
        return r;
    }
}
