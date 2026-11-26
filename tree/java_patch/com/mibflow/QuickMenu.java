/*
 * MIBFlow Quick Menu on the Virtual Cockpit (ported to LuKa MHI2Q-2026-10-29 for MIBFlow 2.0).
 *
 * Long press of the left steering-wheel roller on the VC map tab opens a 3-row (classic) or
 * 5-row scrolling (red, 2.1.0) menu that
 * maneuver_render draws on plane 98 (menu packet type 9).  Plane 98 is temporarily prepended
 * to the OEM-confirmed context of terminal 1; rolling selects, OK applies after close:
 *   0 Phone <-> Audi map   1 guidance VC+HUD   2 CarPlay cards Hidden/Shown (LuKa alt_url)
 * GEM "Telefon / Audi - tryb klasyczny" (mibflow_quickmenu.off) keeps the old direct toggle.
 *
 * Original MIBFlow design; LuKa base (c) 2026 LuKa (@LuKa_dev). GPL-3.0.
 */
package com.mibflow;

import com.luka.carplay.cluster.ClusterLayerController;
import com.luka.carplay.core.AltScreenModule;
import com.luka.carplay.core.CarPlayApp;
import com.luka.carplay.framework.Log;
import com.luka.carplay.rgd.RendererServer;

import de.audi.atip.base.IFrameworkAccess;
import de.audi.atip.hmi.HMIService;
import de.audi.atip.hmi.view.IDisplayManager;
import de.audi.tghu.fwhmi.DisplayManagerMIB2High;

public final class QuickMenu {
    private static final String TAG = "MIBFlowMenu";
    private static final int HIDDEN = 0, REQUESTED = 1, PRESENTED = 2, CLOSING = 3;
    private static final int MENU_PLANE = 98;
    private static final Object LOCK = new Object();
    /* Short window after a close in which a not-yet-ready renderer frame is the menu teardown,
     * not a lost presentation (MIBFlow 1.3.4 fix; avoids the OEM arrow flash). */
    private static final long SETTLE_MS = 1500L;

    private static int state = HIDDEN;
    private static int selected;
    /* 2.1.0: 5 rows (map, arrows, cards, map position, when far) when the RED program runs
     * (it reports itself); the classic 1.3.4 program can draw only the first 3. */
    private static int rows = 3;
    private static int session;
    private static int menuContext = -1;
    private static int publishToken;
    private static int generation;
    private static int revision;
    private static int[] originalLayers;
    private static IDisplayManager menuDm;
    private static boolean workerRunning;
    private static boolean rendererPeerLost;
    private static boolean sessionStopping;
    private static boolean layersInstalled;
    private static volatile boolean surfaceRefresh;
    /* 2.6.3: after a close plane 98 stays transparent until the renderer's first maneuver frame
     * (ARROWS_HOLD_MS only writes a log line).  Lock-free: read from ClusterLayerController.applyNow. */
    private static final long ARROWS_HOLD_MS = 600L;
    private static volatile boolean arrowsHold;
    private static volatile long arrowsHoldStartMs;
    private static volatile int arrowsHoldId;
    private static volatile int arrowsHoldSeq;
    private static volatile boolean rowDirty;
    private static long lastRefresh;
    private static int rollSource;
    private static int actionRow = -1;
    /* 1.0.2-beta14: a click on a row that stays open (Android Auto zoom) - applied by the worker */
    private static int liveRow = -1;
    private static boolean actionRunning;
    private static boolean menuNative1x;
    /* 2.6.6: with a guidance frame on the VC (black KDK backing visible) the backing stays under the open
     * menu, so closing it shows black for the ~0.3 s the renderer needs, not a transparent hole.
     * Without a frame (no route) nothing changes.  Decided once per open, cleared on close. */
    private static volatile boolean keepBacking;
    public static boolean keepBackingUnderMenu() { return keepBacking; }
    private static volatile long settleUntil;
    private static volatile int settleSession = -1;

    private QuickMenu() { }

    /* ------------------------------------------------------------------ input */

    public static void onLongPress(int sessionId) {
        boolean classic = false;
        synchronized (LOCK) {
            if (actionRunning) return;
            if (state != HIDDEN) { requestCloseLocked("long-press"); return; }
            if (Features.on(Features.QUICKMENU_CLASSIC)) {
                classic = true;
            } else {
                if (!AltScreenModule.mibflowSessionActive() || !InputSurface.allowed()) {
                    Log.w(TAG, "open refused: no CarPlay session or confirmed map tab");
                    return;
                }
                if (AltScreenModule.isSmallScreenViewArea()) {
                    Log.w(TAG, "open refused: quick menu requires full-screen VC");
                    return;
                }
                menuNative1x = Features.on(Features.MENU_NATIVE_1X);
                session = sessionId;
                rendererPeerLost = false;
                sessionStopping = false;
                selected = 0;
                rows = MenuActions.menuRows();
                if (rows <= 0) {
                    /* 1.0.2-beta17: say which of the two (car log 2026-11-22 could not tell) */
                    boolean off = new java.io.File(MenuActions.AA_MENU_OFF_MARKER).exists();
                    Log.w(TAG, "open refused: " + (off ? "Android Auto menu switched OFF in GEM (" + MenuActions.AA_MENU_OFF_MARKER + ")"
                        : "RED renderer not reported (/tmp/mibflow_maneuver_variant=" + MenuActions.readFirstLine("/tmp/mibflow_maneuver_variant") + ")"));
                    return;
                }
                revision = 0;
                rowDirty = false;
                rollSource = 0;
                state = REQUESTED;
                generation++;
                if (++publishToken <= 0) publishToken = 1;
                Log.w(TAG, "REQUEST token=" + publishToken + " session=" + sessionId + " rows=" + rows);
                startWorkerLocked();
            }
        }
        if (classic) AltScreenModule.mibflowToggleMap(sessionId);
    }

    /** Left-roller OK while the menu is open: apply the selected row after closing. */
    public static boolean onOk() {
        synchronized (LOCK) {
            if (state == HIDDEN) return false;
            if (state == PRESENTED && !sessionStopping && !rendererPeerLost
                    && AltScreenModule.mibflowSessionActive()
                    && AltScreenModule.mibflowSession() == session && InputSurface.allowed()) {
                if (MenuActions.staysOpen(selected)) {
                    /* 1.0.2-beta14: the Android Auto zoom steps in place; the menu shows the new value
                     * and a note that AA reconnects (2.5 s after the last click). */
                    liveRow = selected;
                    return true;
                }
                actionRow = selected;
            }
            requestCloseLocked("ok-apply-after-close");
            return true;
        }
    }

    /** source 1 = raw encoder, 2 = stock BAP MapScale. */
    public static boolean onEncoder(int delta, int source) {
        synchronized (LOCK) {
            if (state == HIDDEN) return false;
            if (!AltScreenModule.mibflowSessionActive() || AltScreenModule.mibflowSession() != session
                    || !InputSurface.allowed()) {
                requestCloseLocked("encoder-context-lost");
                return true;
            }
            if (state != PRESENTED || delta == 0) return true;
            if (rollSource == 0) {
                rollSource = source;
                Log.w(TAG, source == 1 ? "INPUT raw-encoder" : "INPUT stock-map-scale");
            }
            if (rollSource != source) return true;
            int d = QuickMenuDirection.normalize(delta, source);
            if (d != 0) {
                selected = (selected + d + rows) % rows;
                rowDirty = true;
                Log.w(TAG, "ROLL queued row=" + selected + " revision=" + (++revision));
            }
            return true;
        }
    }

    /** Stock MapScale (roller turn) while the menu is open: consumed, never zooms the map. */
    public static boolean onStockRoll(int steps) {
        return onEncoder(steps > 0 ? 1 : (steps < 0 ? -1 : 0), 2);
    }

    public static boolean isOpen() {
        synchronized (LOCK) { return state != HIDDEN; }
    }

    /** Diagnostics only: lock-free (callers may hold other module locks). */
    public static boolean isOpenRelaxed() { return state != HIDDEN; }

    /** True for SETTLE_MS after a close (renderer teardown is expected, not a lost frame). */
    public static boolean settling() {
        long until = settleUntil;
        if (until == 0L) return false;
        long now = System.currentTimeMillis();
        /* Bound to the closing session, and robust to wall-clock steps (GPS/RTC set):
         * a clock that jumped back would otherwise stretch the window far beyond SETTLE_MS. */
        if (now >= until || now < until - SETTLE_MS) return false;
        return AltScreenModule.mibflowSessionActive() && AltScreenModule.mibflowSession() == settleSession;
    }

    public static void onViewAreaMode(int mode) {
        synchronized (LOCK) {
            if (mode == 1 && state != HIDDEN) requestCloseLocked("view-small");
        }
    }

    public static void onSessionStop() {
        settleUntil = 0L;
        arrowsHold = false;
        synchronized (LOCK) {
            sessionStopping = true;
            if (state != HIDDEN || menuContext >= 0) requestCloseLocked("session-stop");
        }
    }

    public static void mibflowOnRendererPeerLost() {
        synchronized (LOCK) {
            rendererPeerLost = true;
            if (state != HIDDEN || menuContext >= 0) requestCloseLocked("renderer-peer-lost");
        }
    }

    public static void onSurfaceFrame() { surfaceRefresh = true; }

    /** 2.6.3: true while plane 98 must stay transparent after a menu close: from the close until
     *  the renderer reports a frame NEWER than the menu-off packet.  Time alone never ends it (a
     *  late or stuck renderer still holds the menu picture); only a new menu or a session stop
     *  do (a restarted renderer ends it with its first frame).  Lock-free: read from applyNow. */
    public static boolean arrowsHeldAfterClose() {
        return arrowsHold && RendererServer.mibflowReadySeq() == arrowsHoldSeq;
    }

    /** RendererServer: an accepted FRAME_READY (not a stale one).  The caller reapplies the layers. */
    public static void onRendererFrameReady() {
        if (!arrowsHold || RendererServer.mibflowReadySeq() == arrowsHoldSeq) return;
        arrowsHold = false;
        Log.w(TAG, "close: maneuver frame " + (System.currentTimeMillis() - arrowsHoldStartMs)
            + " ms after the menu was hidden; arrows plane shown");
    }

    /** seq = RendererServer.mibflowClearSeq() of the menu-off packet (captured under the renderer
     *  lock when that packet was queued), so a frame that arrives while this runs is not missed. */
    private static void startArrowsHold(int seq) {
        final int id = ++arrowsHoldId;
        arrowsHoldStartMs = System.currentTimeMillis();   /* log only; the car's J9 has no System.nanoTime (2.6.3: NoSuchMethodError) */
        arrowsHoldSeq = seq;
        arrowsHold = true;
        if (!arrowsHeldAfterClose()) { onRendererFrameReady(); return; }   /* the frame is already there */
        Thread t = new Thread(new Runnable() {
            public void run() {
                /* counted in sleeps, not on a clock: no nanoTime on this JVM, and the wall clock can jump */
                for (long waited = 0L; arrowsHeldAfterClose() && arrowsHoldId == id && waited < ARROWS_HOLD_MS; waited += 20L) pause(20L);
                if (arrowsHeldAfterClose() && arrowsHoldId == id)
                    Log.w(TAG, "close: no maneuver frame within " + ARROWS_HOLD_MS
                        + " ms; arrows plane stays hidden until the renderer reports one");
            }
        }, "mibflow-arrows-hold");
        t.setDaemon(true);
        try { t.start(); } catch (Throwable e) { /* log only */ }
    }

    public static boolean acceptsToken(int token) {
        synchronized (LOCK) {
            return (state == REQUESTED || state == PRESENTED) && publishToken == token
                && !sessionStopping && !rendererPeerLost
                && AltScreenModule.mibflowSessionActive() && AltScreenModule.mibflowSession() == session;
        }
    }

    /* ----------------------------------------------------------------- worker */

    private static void requestCloseLocked(String why) {
        if (!"ok-apply-after-close".equals(why)) actionRow = -1;
        liveRow = -1;
        if (state == HIDDEN && menuContext < 0) return;
        if (state != CLOSING) {
            state = CLOSING;
            generation++;
            Log.w(TAG, why);
        }
        startWorkerLocked();
    }

    private static void startWorkerLocked() {
        if (workerRunning) return;
        workerRunning = true;
        Thread t = new Thread(new Runnable() { public void run() { workerLoop(); } }, "mibflow-menu");
        t.setDaemon(true);
        t.start();
    }

    private static void workerLoop() {
        while (true) {
            int st, gen;
            synchronized (LOCK) {
                st = state;
                gen = generation;
                if (st == HIDDEN) { workerRunning = false; return; }
            }
            try {
                if (st == REQUESTED) {
                    if (!performOpen(gen)) {
                        synchronized (LOCK) { requestCloseLocked("open-failed"); }
                    }
                } else if (st == PRESENTED) {
                    if (!presentationStillValid(gen)) {
                        synchronized (LOCK) { requestCloseLocked("watchdog: presentation invalid -> fail-close"); }
                        continue;
                    }
                    int lr, ls;
                    synchronized (LOCK) { lr = liveRow; liveRow = -1; ls = session; }
                    if (lr >= 0) {
                        boolean done = MenuActions.apply(lr, ls);
                        MenuActions.reportResult(MenuActions.rowName(lr), done, "row=" + lr + " (menu stays open)");
                        rowDirty = true;
                    }
                    long now = System.currentTimeMillis();
                    boolean published = false;
                    if (rowDirty || now - lastRefresh >= 1000L) {
                        rowDirty = false;
                        published = publishCurrent();
                        lastRefresh = now;
                    }
                    if (surfaceRefresh || published) {
                        surfaceRefresh = false;
                        if (!refreshPresentation(gen)) {
                            synchronized (LOCK) { requestCloseLocked("surface-refresh-failed"); }
                        }
                    }
                    pause(120L);
                } else if (st == CLOSING) {
                    performClose();
                }
            } catch (Throwable t) {
                Log.w(TAG, "menu worker exception -> fail-close: " + t);
                synchronized (LOCK) { requestCloseLocked("worker-exception"); }
                pause(120L);
            }
        }
    }

    private static boolean performOpen(int gen) {
        IDisplayManager dm = displayManager();
        if (dm == null || !requestStillCurrent(gen)) return false;
        long t0 = System.currentTimeMillis();
        int ctx = -1;
        while (System.currentTimeMillis() - t0 < 2500L) {
            if (!requestStillCurrent(gen)) return false;
            ctx = confirmed(dm);
            if (ctx >= 0 && ctx != 72) break;
            pause(50L);
        }
        if (ctx < 0 || ctx == 72) { Log.w(TAG, "open timeout waiting OEM context confirmation"); return false; }
        int[] base = cloneLayers(dm.getDisplayables(ctx));
        if (base == null || base.length == 0) return false;
        pause(60L);
        if (!requestStillCurrent(gen) || !snapshotStillCurrent(dm, ctx, base)) return false;
        synchronized (LOCK) {
            if (state != REQUESTED || generation != gen) return false;
            menuDm = dm;
            menuContext = ctx;
            originalLayers = cloneLayers(base);
        }
        arrowsHold = false;
        keepBacking = menuNative1x && ClusterLayerController.mibflowBackingOpacity() > 0;
        RendererServer.mibflowSetGuidanceAllowed(false);
        hideLayer(dm);
        int[] withMenu = prependLayer(base);
        if (!replaceLayers(dm, ctx, base, withMenu)) return false;
        synchronized (LOCK) { layersInstalled = true; }
        long t1 = System.currentTimeMillis();
        boolean published = false;
        while (System.currentTimeMillis() - t1 < 2500L) {
            if (!requestStillCurrent(gen) || !snapshotStillCurrent(dm, ctx, withMenu)) return false;
            if (publishCurrent()) { published = true; break; }
            pause(50L);
        }
        if (!published) return false;
        long t2 = System.currentTimeMillis();
        while (System.currentTimeMillis() - t2 < 2500L) {
            if (!requestStillCurrent(gen) || !snapshotStillCurrent(dm, ctx, withMenu)) return false;
            int token;
            synchronized (LOCK) { token = publishToken; }
            if (RendererServer.mibflowMenuFrameReady(token) && presentSnapshot(dm, ctx, base, token)) {
                synchronized (LOCK) {
                    if (state != REQUESTED || generation != gen) return false;
                    state = PRESENTED;
                    surfaceRefresh = false;
                    rowDirty = false;
                    lastRefresh = System.currentTimeMillis();
                    Log.w(TAG, "PRESENTED token=" + token + " ctx=" + ctx);
                }
                return true;
            }
            pause(50L);
        }
        Log.w(TAG, "open timeout waiting FRAME_READY");
        return false;
    }

    private static boolean presentSnapshot(IDisplayManager dm, int ctx, int[] base, int token) {
        if (!RendererServer.mibflowMenuFrameReady(token)) return false;
        int[] withMenu = prependLayer(base);
        if (!snapshotStillCurrent(dm, ctx, withMenu)) return false;
        boolean locked = false;
        try {
            dm.lockDisplayAndWait(1);
            locked = true;
            if (!snapshotStillCurrent(dm, ctx, withMenu)) return false;
            if (menuNative1x) {
                dm.setCropping(MENU_PLANE, 1, 0, 0, 210, 153, 1091, 110, 210, 153);
                dm.setPosition(102, 1, 1091, 110);
                if (!keepBacking) synchronized (ClusterLayerController.mibflowRecordLock()) {
                    dm.setOpacity(101, 1, 0);
                    dm.setOpacity(102, 1, 0);
                    ClusterLayerController.mibflowNoteOpacity(101, 0);
                    ClusterLayerController.mibflowNoteOpacity(102, 0);
                }
            } else {
                dm.setCropping(MENU_PLANE, 1, 0, 0, 328, 180, 449, 87, 541, 297);
            }
            synchronized (ClusterLayerController.mibflowRecordLock()) {
                dm.setOpacity(MENU_PLANE, 1, 100);
                ClusterLayerController.mibflowNoteOpacity(MENU_PLANE, 100);
            }
            return true;
        } finally {
            if (locked) dm.unlockDisplayAndWait(1);
        }
    }

    private static void performClose() {
        int row, sess;
        boolean sessionOk, restored;
        IDisplayManager dm;
        int ctx;
        int[] base;
        boolean installed;
        settleSession = session;
        settleUntil = System.currentTimeMillis() + SETTLE_MS;
        synchronized (LOCK) {
            row = actionRow;
            actionRow = -1;
            sess = session;
            actionRunning = row >= 0;
            dm = menuDm;
            ctx = menuContext;
            base = cloneLayers(originalLayers);
            installed = layersInstalled;
            sessionOk = !rendererPeerLost && !sessionStopping && AltScreenModule.mibflowSessionActive()
                && AltScreenModule.mibflowSession() == session;
        }
        settleSession = sess;
        if (!sessionOk) settleUntil = 0L;   /* no settle window across a lost session/renderer */
        restored = !installed;
        /* Guidance OFF is applied while the menu still owns plane 98 and before guidance
         * packets are re-allowed: RouteGuidance ends the BAP route (surface preserved, no
         * CLEAR) so neither the renderer release nor reconcile/reapply below can replay the
         * old maneuver tile.  Guidance ON keeps the post-close order (it needs the renderer). */
        boolean preApplied = false;
        if (row == 1 && sessionOk && MenuActions.guidanceState() == 0) {
            /* The toggle is attempted ONCE (never re-run after close: a partial success could
             * switch the arrows back on).  The outcome is verified against the target state
             * and reported - a failure is visible in the log and in the GEM diagnostics. */
            boolean done = false;
            String why = "";
            try {
                done = MenuActions.apply(row, sess);
            } catch (Throwable t) {
                why = " exception=" + t;
            }
            int now = MenuActions.guidanceState();
            boolean off = now == 1;
            if (off) {
                Log.w(TAG, "guidance OFF setting saved before renderer release");
                MenuActions.reportResult("guidance OFF", "SAVED", "setting=OFF");
            } else {
                Log.w(TAG, "guidance OFF FAILED (apply=" + done + ", state=" + now + why + ") - arrows may stay on");
                MenuActions.reportResult("guidance OFF", false, "apply=" + done + " state=" + now + why);
            }
            preApplied = true;
        }
        try {
            hideLayer(dm);
            if (installed && dm != null && base != null) {
                for (int i = 0; i < 3 && !restored; i++) {
                    restored = replaceLayers(dm, ctx, prependLayer(base), base);
                    if (!restored) pause(40L);
                }
            }
        } catch (Throwable t) {
            Log.w(TAG, "restore failed: " + t);
        }
        try {
            /* 2.6.2: the renderer needs ~0.3 s (034 car log) to replace the menu picture in its
             * surface with the maneuver.  Until it reports that frame, ClusterLayerController keeps
             * plane 98 transparent (the black KDK backing is shown at once and covers the stock
             * arrows), so neither the menu picture at arrow geometry nor a stale tile can show. */
            boolean offSent = RendererServer.mibflowMenuOff(sessionOk);
            if (offSent && restored) startArrowsHold(RendererServer.mibflowClearSeq());
        } catch (Throwable t) {
            Log.w(TAG, "renderer OFF failed: " + t);
        }
        synchronized (LOCK) {
            menuDm = null;
            menuContext = -1;
            originalLayers = null;
            layersInstalled = false;
            state = HIDDEN;
            keepBacking = false;
            rollSource = 0;
            generation++;
            Log.w(TAG, restored ? "HIDDEN restore=OK input=released" : "HIDDEN restore=SKIPPED_OR_FAILED input=released");
        }
        try {
            AltScreenModule.mibflowReconcile();
            ClusterLayerController.reapply();
            if (row >= 0 && !preApplied && restored && sessionOk) {
                boolean done = MenuActions.apply(row, sess);
                if (row == 1) MenuActions.reportResult("guidance ON", done ? "SAVED" : "FAILED", "setting only (arrows appear with the next maneuver)");
                else MenuActions.reportResult(MenuActions.rowName(row), done, "row=" + row);
            } else if (row >= 0 && !preApplied) {
                MenuActions.reportResult("row " + row, false, "not applied: restored=" + restored + " session=" + sessionOk);
            }
        } catch (Throwable t) {
            Log.w(TAG, "post-close failed: " + t);
        } finally {
            synchronized (LOCK) { actionRunning = false; }
        }
    }

    private static boolean refreshPresentation(int gen) {
        IDisplayManager dm;
        int ctx, token;
        int[] base;
        synchronized (LOCK) {
            if (state != PRESENTED || generation != gen) return false;
            dm = menuDm;
            ctx = menuContext;
            token = publishToken;
            base = cloneLayers(originalLayers);
        }
        return presentationStillValid(gen) && presentSnapshot(dm, ctx, base, token);
    }

    private static boolean presentationStillValid(int gen) {
        IDisplayManager dm;
        int ctx, sess;
        int[] base;
        synchronized (LOCK) {
            if (state != PRESENTED || generation != gen) return true;
            dm = menuDm;
            ctx = menuContext;
            sess = session;
            base = cloneLayers(originalLayers);
        }
        return AltScreenModule.mibflowSessionActive() && AltScreenModule.mibflowSession() == sess
            && !AltScreenModule.isSmallScreenViewArea() && InputSurface.allowed()
            && base != null && snapshotStillCurrent(dm, ctx, prependLayer(base));
    }

    private static boolean requestStillCurrent(int gen) {
        synchronized (LOCK) {
            return state == REQUESTED && generation == gen && AltScreenModule.mibflowSessionActive()
                && AltScreenModule.mibflowSession() == session && !AltScreenModule.isSmallScreenViewArea()
                && InputSurface.allowed();
        }
    }

    private static boolean snapshotStillCurrent(IDisplayManager dm, int ctx, int[] layers) {
        try {
            return dm != null && confirmed(dm) == ctx && sameLayers(layers, dm.getDisplayables(ctx));
        } catch (Throwable t) {
            Log.w(TAG, "OEM context/layers changed");
            return false;
        }
    }

    private static boolean publishCurrent() {
        int token, row;
        synchronized (LOCK) {
            if (state != REQUESTED && state != PRESENTED) return false;
            token = publishToken;
            row = selected;
        }
        int n;
        synchronized (LOCK) { n = rows; }
        boolean aa = com.luka.carplay.core.CarPlayApp.isAndroidAutoActive();
        return RendererServer.publishMibflowMenu(1, row, AltScreenModule.isManualAudi() ? 1 : 0,
            MenuActions.guidanceState(), MenuActions.overlaysState(), token,
            com.luka.carplay.cluster.ClusterLayerController.isKdkVisible() ? 1 : 0, menuNative1x ? 0 : 1,
            MenuActions.alignState(), MenuActions.farState(), n,
            MenuActions.rowIds(n), DisplayPrefs.themeState(), DisplayPrefs.sizeState(aa), DisplayPrefs.zoneState(aa),
            DisplayPrefs.smallViewState(), DisplayPrefs.extrasState(),
            aa && MenuActions.aaReconnectPending() ? 1 : 0);
    }

    /* ----------------------------------------------------------------- helpers */

    private static void hideLayer(IDisplayManager dm) {
        if (dm == null) return;
        boolean locked = false;
        try {
            dm.lockDisplayAndWait(1);
            locked = true;
            synchronized (ClusterLayerController.mibflowRecordLock()) {
                dm.setOpacity(MENU_PLANE, 1, 0);
                ClusterLayerController.mibflowNoteOpacity(MENU_PLANE, 0);
            }
        } finally {
            if (locked) dm.unlockDisplayAndWait(1);
        }
    }

    private static int confirmed(IDisplayManager dm) {
        return dm instanceof DisplayManagerMIB2High ? ((DisplayManagerMIB2High) dm).mibflowConfirmedContext() : -1;
    }

    private static IDisplayManager displayManager() {
        IFrameworkAccess fw = CarPlayApp.framework();
        HMIService hmi = fw == null ? null : fw.getHMIService();
        return hmi == null ? null : hmi.getDisplayManager();
    }

    private static boolean replaceLayers(IDisplayManager dm, int ctx, int[] expected, int[] layers) {
        return dm instanceof DisplayManagerMIB2High
            && ((DisplayManagerMIB2High) dm).mibflowReplaceLayers(ctx, expected, layers);
    }

    private static int[] cloneLayers(int[] a) {
        if (a == null) return null;
        int[] b = new int[a.length];
        System.arraycopy(a, 0, b, 0, a.length);
        return b;
    }

    private static int[] prependLayer(int[] a) {
        int n = 1;
        for (int i = 0; i < a.length; i++) if (a[i] != MENU_PLANE) n++;
        int[] b = new int[n];
        b[0] = MENU_PLANE;
        int j = 1;
        for (int i = 0; i < a.length; i++) if (a[i] != MENU_PLANE) b[j++] = a[i];
        return b;
    }

    private static boolean sameLayers(int[] a, int[] b) {
        if (a == null || b == null || a.length != b.length) return false;
        for (int i = 0; i < a.length; i++) if (a[i] != b[i]) return false;
        return true;
    }

    private static void pause(long ms) {
        try { Thread.sleep(ms); } catch (Throwable t) { /* ignore */ }
    }
}
