/* MIBFlow (L1.2 bridge, ported to LuKa MHI2Q-2026-10-29 for MIBFlow 2.0):
 * latest desired surface + explicit reacquire ("Odswiez mape CarPlay VC teraz"), bounded retries.
 * Included after alt_show_ui_for_mode. Stock calls remain on LuKa's command
 * worker. This watcher never keeps a borrowed AirPlay session pointer.
 */
static pthread_mutex_t mf_surface_lock = PTHREAD_MUTEX_INITIALIZER;
static pthread_t mf_surface_thread;
static int mf_surface_run, mf_surface_created, mf_surface_exited = 1;
static unsigned mf_surface_failure_serial;

static void mibflow_surface_send_failed(uint32_t gen)
{
    /* Late completions cannot re-arm a replacement transport. An older failure
     * in the SAME generation re-applies only the latest persisted preference. */
    if (!alt_generation_is_current(gen)) return;
    pthread_mutex_lock(&mf_surface_lock);
    if (mf_surface_run) ++mf_surface_failure_serial;
    pthread_mutex_unlock(&mf_surface_lock);
}

/* MIBFlow 2.0.5: every refresh state change is published at once to its OWN file,
 * independent of incoming video - "no keyframe" happens exactly when frames stop, so
 * piggy-backing on the per-frame hook status could lose the final outcome. */
static void mf_vc_refresh_set(const char *state, int tries, uint32_t gen)
{
    char text[200], wall[16];
    time_t now_wall = time(NULL);
    struct tm tmv;
    g_mf_vc_refresh = state;
    if (localtime_r(&now_wall, &tmv)) strftime(wall, sizeof(wall), "%H:%M:%S", &tmv);
    else snprintf(wall, sizeof(wall), "?");
    snprintf(text, sizeof(text), "written=%s\nresult=%s\nrequests=%d\ngen=%u\nidr_received_total=%u\n",
             wall, state, tries, (unsigned)gen, g_mf_vc_idr_seq);
    mf_vc_write_file("/tmp/mibflow_vc_refresh.status", text);
}

static void *mibflow_surface_watch_main(void *arg)
{
    uint32_t last_gen = 0;
    int last_pref = -2, pending = 0, want_idr = 0, idr_tries = 0;
    uint32_t idr_gen = 0;          /* generation whose showUI was accepted for this refresh */
    uint64_t idr_next = 0;
    int idr_wait = 0;              /* a request was accepted: now waiting for a REAL keyframe */
    unsigned idr_seq0 = 0;
    uint64_t idr_requested_at = 0;  /* 2.0.8: a refresh that never got a session/showUI ends */
    unsigned seen_failure = 0, failures = 0;
    uint64_t next_try = 0;
    (void)arg;
    for (;;) {
        int run, pref, marker = 0;
        unsigned failure_serial;
        uint32_t gen;
        uint64_t now;
        struct timespec pause = {0, 200L * 1000000L};
        pthread_mutex_lock(&mf_surface_lock);
        run = mf_surface_run;
        failure_serial = mf_surface_failure_serial;
        pthread_mutex_unlock(&mf_surface_lock);
        if (!run) break;

        /* GEM words that change the URL: ETA choice, small-view cards, map-only URL variant */
        pref = (mibflow_surface_pref() + 1) * 16 + mibflow_small_cards_hidden() * 4
             + mibflow_map_only_variant();
        gen = alt_generation_for_session(NULL);
        now = alt_timing_now_us();
        /* Consuming the file transfers the request to local pending state.
         * Failure to enqueue MUST NOT consume pending. A second file created
         * during a send is processed on the next iteration. */
        if (access(MIBFLOW_REACQUIRE_FILE, F_OK) == 0) {
            if (unlink(MIBFLOW_REACQUIRE_FILE) == 0 || errno == ENOENT) {
                marker = 1;
                want_idr = 1;          /* a new refresh restarts the IDR budget */
                idr_gen = 0;
                idr_tries = 0;
                idr_wait = 0;
                idr_requested_at = now;
                mf_vc_refresh_set("requested", 0, gen);
            }
        }
        /* 2.1.1: a View change re-sends showUI through LuKa's own viewArea-ack path
         * (only when the URL differs); the 2.1.0 zone watcher here is gone. */
        if (gen != last_gen || pref != last_pref || marker) {
            pending = 1;
            next_try = 0;
            failures = 0;
        }
        if (failure_serial != seen_failure) {
            unsigned delay_ms;
            pending = 1;
            if (failures < 5) ++failures;
            delay_ms = failures == 1 ? 500u : failures == 2 ? 1000u :
                       failures == 3 ? 2000u : 5000u;
            next_try = now + (uint64_t)delay_ms * 1000u;
        }
        seen_failure = failure_serial;
        last_gen = gen;
        last_pref = pref;
        if (pending && gen && now >= next_try) {
            int rc = alt_show_ui_for_mode(gen, alt_zone_mode_get(), "mibflow-badges");
            if (rc == 0 && want_idr && !idr_gen) {
                idr_gen = gen;          /* showUI admitted: the keyframe request follows below */
                idr_next = now;
            }
            /* 0 means queue admission, not display acknowledgement.
             * An asynchronous failure re-arms via alt_showui_done above. */
            if (rc == 0) {
                pending = 0;
                next_try = now + 500000u;
            } else {
                unsigned delay_ms;
                if (failures < 5) ++failures;
                delay_ms = failures == 1 ? 500u : failures == 2 ? 1000u :
                           failures == 3 ? 2000u : 5000u;
                next_try = now + (uint64_t)delay_ms * 1000u;
            }
            LOG_WARN(LOG_MODULE, "MIBFlow surface gen=%u pref=%d enqueue=%d pending=%d",
                     (unsigned)gen, pref, rc, pending);
        }
        /* Keyframe for an explicit refresh, tracked separately from showUI.  Success is a
         * keyframe actually RECEIVED from the phone (g_mf_vc_idr_seq moved), not the request
         * being queued: alt_request_cluster_idr() also returns 0 when its limiter coalesces
         * the request.  Up to 5 requests, each followed by a 2 s wait; same generation only
         * (a new session brings its own stream-start keyframe). */
        if (want_idr && !idr_gen && idr_requested_at && now - idr_requested_at > 10000000u) {
            LOG_WARN(LOG_MODULE, "MIBFlow refresh: not started within 10 s (gen=%u, showUI not admitted)", (unsigned)gen);
            mf_vc_refresh_set(gen ? "not-started-showui-failed" : "not-started-no-session", 0, gen);
            want_idr = 0; idr_wait = 0; idr_requested_at = 0;
        }
        if (want_idr && idr_gen) {
            if (idr_gen != gen) {
                LOG_WARN(LOG_MODULE, "MIBFlow refresh: session changed %u -> %u, keyframe wait dropped",
                         (unsigned)idr_gen, (unsigned)gen);
                mf_vc_refresh_set("dropped-new-session", idr_tries, gen);
                want_idr = 0; idr_gen = 0; idr_wait = 0;
            } else if (idr_wait && g_mf_vc_idr_seq != idr_seq0) {
                LOG_WARN(LOG_MODULE, "MIBFlow refresh: keyframe received after %d request(s)", idr_tries);
                mf_vc_refresh_set("keyframe-received", idr_tries, gen);
                want_idr = 0; idr_gen = 0; idr_wait = 0;
            } else if (now >= idr_next) {
                if (idr_tries >= 5) {
                    LOG_WARN(LOG_MODULE, "MIBFlow refresh: NO keyframe after %d requests; left to LuKa recovery", idr_tries);
                    mf_vc_refresh_set("no-keyframe-after-5", idr_tries, gen);
                    want_idr = 0; idr_gen = 0; idr_wait = 0;
                } else {
                    int irc;
                    idr_seq0 = g_mf_vc_idr_seq;
                    irc = alt_request_cluster_idr(gen, "mibflow-reacquire");
                    ++idr_tries;
                    if (irc == 0) {
                        idr_wait = 1;
                        idr_next = now + 2000000u;       /* wait 2 s for the keyframe itself */
                        mf_vc_refresh_set("waiting-keyframe", idr_tries, gen);
                    } else {
                        idr_wait = 0;
                        idr_next = now + (uint64_t)idr_tries * 500000u;
                        mf_vc_refresh_set("request-error", idr_tries, gen);
                    }
                    LOG_WARN(LOG_MODULE, "MIBFlow refresh: keyframe request %d/5 rc=%d", idr_tries, irc);
                }
            }
        }
        nanosleep(&pause, NULL);
    }
    pthread_mutex_lock(&mf_surface_lock);
    mf_surface_exited = 1;
    pthread_mutex_unlock(&mf_surface_lock);
    return NULL;
}

static void mibflow_surface_watch_start(void)
{
    pthread_mutex_lock(&mf_surface_lock);
    if (!mf_surface_created) {
        mf_surface_run = 1;
        mf_surface_exited = 0;
        if (pthread_create(&mf_surface_thread, NULL, mibflow_surface_watch_main, NULL) == 0)
            mf_surface_created = 1;
        else {
            mf_surface_run = 0;
            mf_surface_exited = 1;
            LOG_WARN(LOG_MODULE, "alt: MIBFlow surface watcher create failed");
        }
    }
    pthread_mutex_unlock(&mf_surface_lock);
}

static int mibflow_surface_watch_stop(void)
{
    unsigned i;
    pthread_mutex_lock(&mf_surface_lock);
    if (!mf_surface_created) { pthread_mutex_unlock(&mf_surface_lock); return 1; }
    mf_surface_run = 0;
    pthread_mutex_unlock(&mf_surface_lock);
    /* Bounded process-exit teardown. No pthread_cancel and no freeing state
     * still reachable by a delayed watcher. Shutdown is called by the hook
     * destructor; on timeout the OS reclaims these workers at process exit. */
    /* 2.0.8: up to 2 s (one watcher pass is a 200 ms pause + a queue admission).  On timeout
     * LuKa's teardown is still skipped ON PURPOSE: the watcher may be inside the command
     * worker / AV state that teardown frees; the process is exiting and the OS reclaims it. */
    for (i = 0; i < 200; ++i) {
        int exited;
        struct timespec pause = {0, 10L * 1000000L};
        pthread_mutex_lock(&mf_surface_lock);
        exited = mf_surface_exited;
        pthread_mutex_unlock(&mf_surface_lock);
        if (exited) {
            pthread_join(mf_surface_thread, NULL);
            pthread_mutex_lock(&mf_surface_lock);
            mf_surface_created = 0;
            pthread_mutex_unlock(&mf_surface_lock);
            return 1;
        }
        nanosleep(&pause, NULL);
    }
    LOG_WARN(LOG_MODULE, "MIBFlow surface watcher shutdown timeout (2 s); LuKa teardown skipped on purpose (watcher may still use it), process-exit reclaim");
    return 0;
}
