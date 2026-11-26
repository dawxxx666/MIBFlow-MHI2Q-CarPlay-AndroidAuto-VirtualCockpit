package de.audi.app.sdsmanager.apps.terminalmode;
import java.io.File;
import de.audi.atip.interapp.terminalmode.TerminalModeDevice;
/* 1.0.2 host test: short voice-key press -> Google Assistant in Android Auto (1.0.2-beta15: on by
 * default, GEM off marker).  TerminalModeSDSHandler must route the short press to TerminalMode for AA unless the off marker exists,
 * keep the CarPlay Siri option separate, and drop it when the device goes away. */
public class AAAssistT {
    static int bad;
    static void chk(String n, boolean ok) { System.out.println((ok ? "PASS " : "FAIL ") + n); if (!ok) bad++; }
    public static void main(String[] a) throws Exception {
        File aa = File.createTempFile("aaassist", ".off"); aa.delete();
        com.mibflow.Features.AA_ASSIST_SHORT = aa.getPath();
        TerminalModeSDSHandler h = new TerminalModeSDSHandler();
        TerminalModeDevice aaDev = new TerminalModeDevice(1, "pixel", TerminalModeDevice.CONN_METHOD_ANDROIDAUTO, true);
        TerminalModeDevice cpDev = new TerminalModeDevice(2, "iphone", TerminalModeDevice.CONN_METHOD_CARPLAY, true);
        TerminalModeDevice off = new TerminalModeDevice(1, "pixel", TerminalModeDevice.CONN_METHOD_ANDROIDAUTO, false);
        chk("no device: car voice control", !h.isTerminalModeSpeechActive());
        h.updateActiveDeviceState(aaDev);
        chk("AA, option ON (default): short press goes to the phone", h.isTerminalModeSpeechActive());
        aa.createNewFile();
        chk("AA, option OFF (marker): car voice control", !h.isTerminalModeSpeechActive());
        chk("option read on every press (applies at once)", !com.mibflow.Features.aaAssistShortPress());
        aa.delete();
        h.updateActiveDeviceState(cpDev);
        boolean siri = com.mibflow.Features.siriShortPress();
        chk("CarPlay: the AA option does not route the press", h.isTerminalModeSpeechActive() == siri);
        h.updateActiveDeviceState(off);
        chk("device gone: car voice control", !h.isTerminalModeSpeechActive());
        aa.createNewFile();
        h.updateActiveDeviceState(aaDev);
        chk("AA, option switched OFF again: car voice control", !h.isTerminalModeSpeechActive());
        aa.delete();
        System.exit(bad == 0 ? 0 : 1);
    }
}
