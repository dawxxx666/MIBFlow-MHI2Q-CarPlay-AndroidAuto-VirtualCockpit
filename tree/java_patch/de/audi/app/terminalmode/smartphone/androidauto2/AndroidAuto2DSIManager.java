/*
 * Replaces the stock AndroidAuto2DSIManager (byte-identical on MU1316 and MU1329; CN differs only
 * in the return type of getSmartphoneProperties(), see java_patch_cn/AndroidAuto2DSIManager.patch).
 * The class is the stock one, rewritten from the decompiled source, with two changes:
 *
 * MIBFlow 1.0 beta4: startService() passes the physical display size through com.mibflow.AndroidAutoDensity
 * (GEM AA size profile).  Before 1.0.2 tools/java/AndroidAutoDensityPatch inserted these two calls into the
 * stock class; it now sees this class in the build output and leaves it alone.
 *
 *
 * MIBFlow 1.0.2: GEM opt-in "Krotki Voice uruchamia Asystenta Google (AA)" (marker
 * /mnt/app/root/mibflow_aa_assist_short.on, default OFF).  The patched TerminalModeSDSHandler then
 * hands the short press of the wheel voice key to TerminalMode (SDSAppHandler) while Android Auto
 * is the active device; with speech free SDSAppHandler calls cancelPrewarm(), which is empty in
 * stock.  Here it replays the stock LONG-press path on SDSAppHandler (pttLongDetected, then
 * pttReleasedAfterLongPress), exactly what the long press does: startSpeechSession() sends the
 * voice key (84) to the phone and the SPEECH owner becomes DEVICE.  Same mechanism as the CarPlay
 * Siri short press (CarPlaySpeechRequestHandler).  With the marker absent nothing changes.
 */
package de.audi.app.terminalmode.smartphone.androidauto2;

import de.audi.app.terminalmode.IContext;
import de.audi.app.terminalmode.INightDayModeHandler;
import de.audi.app.terminalmode.ITerminalModeConfiguration;
import de.audi.app.terminalmode.SmartphoneManager;
import de.audi.app.terminalmode.audio.AudioConnectionState;
import de.audi.app.terminalmode.audio.IAudioManager;
import de.audi.app.terminalmode.audio.IAudioStateListener;
import de.audi.app.terminalmode.device.IActiveDeviceStateListener;
import de.audi.app.terminalmode.device.IDeviceManager;
import de.audi.app.terminalmode.device.TMDevice;
import de.audi.app.terminalmode.dsi.IDSIAppState;
import de.audi.app.terminalmode.dsi.androidauto2.IDSIAndroidAuto2TransferObjectFactory;
import de.audi.app.terminalmode.events.DefaultEventListener;
import de.audi.app.terminalmode.events.IEventBus;
import de.audi.app.terminalmode.events.IEventListener;
import de.audi.app.terminalmode.events.PlaybackInfoChangedEvent;
import de.audi.app.terminalmode.osgi.IServiceManager;
import de.audi.app.terminalmode.smartphone.AbstractDSISmartphoneManager;
import de.audi.app.terminalmode.smartphone.IDSISmartphoneManager;
import de.audi.app.terminalmode.smartphone.IPhoneCallController;
import de.audi.app.terminalmode.smartphone.IPlayerModificationListener;
import de.audi.app.terminalmode.smartphone.ISpeechRequestHandler;
import de.audi.app.terminalmode.statemachine.IStateHandler;
import de.audi.app.terminalmode.statemachine.Resource;
import de.audi.app.terminalmode.statemachine.ResourceState;
import de.audi.app.terminalmode.statemachine.TMState;
import de.audi.atip.interapp.ISDSKeyInterceptor;
import de.audi.atip.log.LogChannel;
import org.dsi.ifc.androidauto2.DSIAndroidAuto2;
import org.dsi.ifc.androidauto2.ServiceConfiguration;
import org.osgi.framework.ServiceReference;

public class AndroidAuto2DSIManager extends AbstractDSISmartphoneManager
        implements IDSISmartphoneManager, IPlayerModificationListener, IActiveDeviceStateListener {
    private static final String LOGCLASS = "AndroidAuto2DSIManager";
    private static final String TM_SDS_HANDLER = "de.audi.app.terminalmode.SDSAppHandler";
    private static final int KEY_VOICE = 84;
    private final DSIAndroidAuto2 dsi;
    private final ISpeechRequestHandler speechRequestHandler;
    private final AudioStateListener audioStateListener;
    private final IDSIAndroidAuto2TransferObjectFactory transferObjectFactory;
    private final ITerminalModeConfiguration configuration;
    private final INightDayModeHandler nightModeHandler;
    private final IPhoneCallController phoneCallController;
    private final IAndroidAuto2RequestHandler requestHandler;
    private final LogChannel lc;
    private final SmartphoneManager.SmartphoneType smartphoneType;
    protected volatile AbstractDSISmartphoneManager.MediaChannelState mediaState;
    private final IAudioManager audioMananger;
    private final IStateHandler stateHandler;
    private final IEventBus eventBus;
    private final IEventListener eventListener;
    private final IDeviceManager deviceManager;
    private volatile TMState currentState;

    public AndroidAuto2DSIManager(DSIAndroidAuto2 dsi, IDSIAndroidAuto2TransferObjectFactory transferObjectFactory,
            ITerminalModeConfiguration configuration, INightDayModeHandler nightModeHandler,
            IAndroidAuto2RequestHandler requestHandler, SmartphoneManager.SmartphoneType smartphoneType,
            IAudioManager audioManager, LogChannel logChannel, IContext context, IEventBus eventBus,
            IDeviceManager deviceManager) {
        super(context, smartphoneType);
        this.dsi = dsi;
        this.transferObjectFactory = transferObjectFactory;
        this.configuration = configuration;
        this.nightModeHandler = nightModeHandler;
        this.requestHandler = requestHandler;
        this.smartphoneType = smartphoneType;
        this.audioMananger = audioManager;
        this.deviceManager = deviceManager;
        this.stateHandler = (IStateHandler)context.get(IStateHandler.class);
        this.eventListener = new AndroidAuto2EventListener();
        this.lc = logChannel;
        this.eventBus = eventBus;
        this.speechRequestHandler = new ISpeechRequestHandler() {
            public void startSpeechSession() {
                toggleButton(KEY_VOICE);
            }

            public void abortActiveSpeechSession() {
                toggleButton(KEY_VOICE);
            }

            public void prewarm() {
            }

            /** Stock: empty.  MIBFlow: the short press, when routed here (GEM opt-in). */
            public void cancelPrewarm() {
                if (!com.mibflow.Features.aaAssistShortPress()) return;
                if (assistantThroughStockLongPress()) return;
                logger.log(1000000, "[%1] voice key short press: SDS handler not found, plain voice key", LOGCLASS);
                toggleButton(KEY_VOICE);
            }

            public void pttReleasedAfterLongPress() {
            }
        };
        this.phoneCallController = new IPhoneCallController() {
            public void hook(boolean b) {
            }

            public void hangup(boolean b) {
            }

            public void flash(boolean b) {
            }
        };
        this.audioStateListener = new AudioStateListener();
        this.mediaState = this.NORMAL;
    }

    /** The stock long-press path on SDSAppHandler (the TerminalMode ISDSKeyInterceptor service). */
    private boolean assistantThroughStockLongPress() {
        try {
            IServiceManager sm = this.context != null ? this.context.getServiceManager() : null;
            ServiceReference[] refs = sm != null ? sm.getServiceReferences(ISDSKeyInterceptor.class) : null;
            for (int i = 0; refs != null && i < refs.length; i++) {
                Object s = sm.getService(refs[i]);
                if (s == null) continue;
                try {
                    if (s instanceof ISDSKeyInterceptor && TM_SDS_HANDLER.equals(s.getClass().getName())) {
                        ISDSKeyInterceptor tm = (ISDSKeyInterceptor)s;
                        this.logger.log(1000000, "[%1] voice key short press -> Google Assistant (stock long-press path)", LOGCLASS);
                        tm.pttLongDetected();
                        tm.pttReleasedAfterLongPress();
                        return true;
                    }
                } finally {
                    sm.releaseService(refs[i]);
                }
            }
        } catch (Throwable t) {
            this.logger.log(1000000, "[%1] voice key short press: stock long-press path failed: %2", LOGCLASS, String.valueOf(t));
        }
        return false;
    }

    /* 1.0.2-beta11 TEST: the console-key option posts Android Auto key codes through this instance. */
    private static volatile AndroidAuto2DSIManager live;

    /** Press + release of an Android Auto key code; false when no Android Auto manager is active. */
    public static boolean mibflowPostKey(int key) {
        AndroidAuto2DSIManager m = live;
        if (m == null) return false;
        m.toggleButton(key);
        return true;
    }

    public void activate() {
        live = this;
        this.logger.log(1000000, "[%1.activate]", LOGCLASS);
        this.audioMananger.addAudioContextListener(this.audioStateListener);
        this.eventBus.registerListener(this.eventListener);
    }

    public void deactivate() {
        if (live == this) live = null;
        this.audioMananger.removeAudioContextListener(this.audioStateListener);
        this.eventBus.unregisterListener(this.eventListener);
    }

    public void startService(TMState state) {
        ServiceConfiguration c = this.transferObjectFactory.createServiceConfiguration();
        c.displayResolutionX = this.configuration.getScreenResolutionX();
        c.displayResolutionY = this.configuration.getScreenResolutionY();
        c.driverPosition = this.configuration.isRightHandDrive() ? 1 : 0;
        c.touchpadAvailable = this.configuration.hasTouchpad();
        c.touchpadResolutionX = this.configuration.getTouchPadResolutionX();
        c.touchpadResolutionY = this.configuration.getTouchPadResolutionY();
        c.touchscreenAvailable = this.configuration.hasTouchscreen();
        c.touchscreenResolutionX = this.configuration.getScreenResolutionX();
        c.touchscreenResolutionY = this.configuration.getScreenResolutionY();
        /* MIBFlow 1.0 beta4: GEM AA size profile (was the AndroidAutoDensityPatch ASM insert on the stock class) */
        c.physicalDisplayHeight = com.mibflow.AndroidAutoDensity.height(this.configuration.getPhysicalDisplayHeight());
        c.physicalDisplayWidth = com.mibflow.AndroidAutoDensity.width(this.configuration.getPhysicalDisplayWidth());
        c.rotaryControllerAvailable = this.configuration.hasKnob();
        c.externalBluetoothPairing = false;
        c.pairingAnnoncement = this.transferObjectFactory.createBluetoothServiceAnnouncement();
        if (this.configuration.getScreenOffsetX() != 0 || this.configuration.getScreenOffsetY() != 0) {
            c.windowOffsetX = this.configuration.getScreenOffsetX();
            c.windowOffsetY = this.configuration.getScreenOffsetY();
            c.windowResolutionX = this.configuration.getWindowResolutionX();
            c.windowResolutionY = this.configuration.getWindowResolutionY();
        }
        this.dsi.startService(c);
        this.currentState = state;
        this.deviceManager.addActiveDeviceListener(this);
    }

    public void updateActiveDeviceState(TMDevice device) {
        if (TMDevice.ConnectionState.ACTIVE.is(device.connectionState())) {
            this.logger.log(1000000, "[%1.updateActiveDeviceState] Update the night flag", LOGCLASS);
            this.dsi.setNightMode(this.nightModeHandler.getRequestedNightMode());
            this.requestModeChange(this.currentState, "startService", null);
            this.deviceManager.removeActiveDeviceListener(this);
        }
    }

    public void skip(boolean forward, int n) {
        for (int i = 0; i < n; ++i) {
            this.toggleButton(forward ? 87 : 88);
        }
    }

    public void seek(boolean forward, boolean pressed) {
        int key = forward ? 90 : 89;
        int action = pressed ? 0 : 1;
        this.dsi.postButtonEvent(key, action);
    }

    public void resume() {
        if (this.mediaState.is(new AbstractDSISmartphoneManager.MediaChannelState[]{this.PAUSE, this.PAUSED_BY_MUTE})) {
            this.toggleButton(126);
            this.mediaState = this.NORMAL;
            this.eventBus.updatePlaybackInfo(new PlaybackInfoChangedEvent(PlaybackInfoChangedEvent.PlaybackState.PLAYING));
        }
    }

    public void pause(boolean byMute) {
        this.toggleButton(127);
        this.mediaState = byMute ? this.PAUSED_BY_MUTE : this.PAUSE;
        this.eventBus.updatePlaybackInfo(new PlaybackInfoChangedEvent(PlaybackInfoChangedEvent.PlaybackState.PAUSED));
    }

    public void requestNightMode(boolean night) {
        this.dsi.setNightMode(night);
    }

    public void responseUpdateMode(TMState state, long id) {
        this.requestHandler.responseUpdateMode(state, id);
    }

    public void requestModeChange(TMState state, String reason, IDSISmartphoneManager.RequestModeChangeCallback cb) {
        this.requestHandler.requestModeChange(state, reason, cb);
    }

    public ISpeechRequestHandler getSpeechRequestHandler() {
        return this.speechRequestHandler;
    }

    public IPhoneCallController getPhoneCallController() {
        return this.phoneCallController;
    }

    private void toggleButton(int key) {
        this.dsi.postButtonEvent(key, 0);
        this.dsi.postButtonEvent(key, 1);
    }

    public IDSISmartphoneManager.ISmartphoneProperties getSmartphoneProperties() {
        return null;
    }

    public void requestConstraintsChange(TMState state, Resource resource, boolean b) {
    }

    protected IDSIAppState createAppState(int a, int b, int c) {
        return null;
    }

    private class AudioStateListener implements IAudioStateListener {
        public void audioStateChanged(AudioConnectionState state) {
        }

        public void audioFocusChanged(boolean focus) {
            lc.log(1000000, "[%1.audioFocusChanged]", LOGCLASS);
            if (!focus) {
                mediaState = NORMAL;
            }
        }
    }

    private class AndroidAuto2EventListener extends DefaultEventListener {
        public void mediaAudioAvailable(boolean available) {
            if (available
                    && stateHandler.getCurrentState().getStateForResource(Resource.AUDIO_MEDIA)
                        .is(new ResourceState[]{ResourceState.PAUSED_BY_MUTE, ResourceState.PAUSED})
                    && audioMananger.resumeAudio(true)) {
                eventBus.updatePlaybackInfo(new PlaybackInfoChangedEvent(PlaybackInfoChangedEvent.PlaybackState.PLAYING));
            }
        }
    }
}
