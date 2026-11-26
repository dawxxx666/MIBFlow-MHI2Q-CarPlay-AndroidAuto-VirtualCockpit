/* MIBFlow layer for LuKa altscreen_hook.c (2.2.0 etap 5: moved out of LuKa's file to keep merges small).
 * Included at the place the code used to stand; it uses what altscreen_hook.c defined above. */
/* MIBFlow 2.0.3 VC diagnostics: receive-side facts for /tmp/mibflow_vc_hook.status */
static volatile unsigned g_mf_vc_idr_requests;
static const char *volatile g_mf_vc_idr_reason = "-";
static volatile int g_mf_vc_link = -1;            /* last forward to altscreen_render: 1 ok, 0 lost */
static volatile unsigned g_mf_vc_idr_seq;        /* keyframes (IDR) actually received from the phone */
static const char *volatile g_mf_vc_refresh = "none";   /* last "Odswiez mape" outcome */
static void mf_vc_hook_note(uint32_t gen, unsigned long frames, int idr_seen, int wait_idr,
                            unsigned invalid_streak, int force)
{
    static uint64_t last_write;
    char text[320], wall[16];
    time_t now_wall = time(NULL);
    struct tm tmv;
    if (!force && !mf_vc_due(&last_write, mf_vc_now_ms(), 2000u)) return;
    if (force) last_write = mf_vc_now_ms();
    if (localtime_r(&now_wall, &tmv)) strftime(wall, sizeof(wall), "%H:%M:%S", &tmv);
    else snprintf(wall, sizeof(wall), "?");
    snprintf(text, sizeof(text),
             "written=%s\ngen=%u\nframes_from_phone=%lu\nfirst_idr_seen=%d\nwaiting_for_idr=%d\n"
             "renderer_link=%d\ninvalid_au_streak=%u\nidr_requests=%u\nlast_idr_reason=%s\n"
             "idr_received=%u\nlast_refresh=%s\n",
             wall, (unsigned)gen, frames, idr_seen, wait_idr, g_mf_vc_link, invalid_streak,
             g_mf_vc_idr_requests, g_mf_vc_idr_reason, g_mf_vc_idr_seq, g_mf_vc_refresh);
    mf_vc_write_file("/tmp/mibflow_vc_hook.status", text);
}
