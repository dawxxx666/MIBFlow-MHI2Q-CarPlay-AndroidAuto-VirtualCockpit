/* MIBFlow layer for LuKa altscreen_hook.c (2.2.0 etap 5: moved out of LuKa's file to keep merges small).
 * Included at the place the code used to stand; it uses what altscreen_hook.c defined above. */
/* MIBFlow 2.2.0 test profile: the physical size sent to the phone, as a percentage of the true
 * 292 x 110 mm (pixels stay 1440x542, aspect kept).  A bigger physical size at the same pixels is
 * a lower density (292 mm -> 125 ppi, 350 mm -> 104 ppi); CarPlay draws UI at a fixed physical
 * size, so apps should draw smaller elements.  Only 100 (default), 120 and 125 are accepted, a
 * marker file holds the number; read for every new CarPlay session (control SETUP). */
#ifndef MIBFLOW_PHYS_PCT_FILE
#define MIBFLOW_PHYS_PCT_FILE "/mnt/app/root/mibflow_phys_pct"
#endif
static int mibflow_phys_pct(void)
{
    char buf[16];
    ssize_t n;
    int v;
    int fd = open(MIBFLOW_PHYS_PCT_FILE, O_RDONLY);
    if (fd < 0) return 100;
    n = read(fd, buf, sizeof(buf) - 1);
    close(fd);
    if (n <= 0) return 100;
    buf[n] = 0;
    v = atoi(buf);
    return (v == 120 || v == 125 || v == 150 || v == 200) ? v : 100;   /* 2.1.9: +50%/+100% strong tests */
}



/* MIBFlow 2.7.0 "more map" test option: the frame size told to the phone.  Marker file value 125
 * -> 1800x678, 133 -> 1920x724 (1.0 beta5: also 115 - see below), anything else / no file -> the real panel 1440x542.  The physical
 * size grows with the pixels (same ppi) so the phone draws the same-sized UI on a bigger canvas;
 * altscreen_render (same table) scales that canvas down into the 1440x542 window.  Read per
 * session, like mibflow_phys_pct. */
#ifndef MIBFLOW_FRAME_PCT_FILE
#define MIBFLOW_FRAME_PCT_FILE "/mnt/app/root/mibflow_frame_pct"
#endif
/* 1.0 beta5: levels 115 (1656x624), 125 (1800x678) and 133 (1920x724) - 133 is the maximum; the 140 test
 * level (2016x758) made the decoder fail to start (the picture never came up on the VC), so it is gone and a
 * stale 140 in the marker file is simply read as the normal 1440x542.  The EFFECTIVE value goes to
 * /tmp/mibflow_frame_eff, which altscreen_render reads, so both sides always agree. */
#ifndef MIBFLOW_FRAME_TMP
#define MIBFLOW_FRAME_TMP "/tmp/mibflow_frame_"
#endif
static int mibflow_frame_valid(int v) { return v == 115 || v == 125 || v == 133; }
static int g_mf_frame_eff = -1;                     /* per process; tests reset it */

/* 1.0.3-beta7 "map in the window" (common/mibflow_window.h): marker mibflow_window_pct = 150/175/200/240.
 * It forces the 1920x724 canvas; the effective level goes to /tmp/mibflow_window_eff (0 = off) for
 * altscreen_render, written every time it is read so a stale value never survives. */
#include "../../common/mibflow_window.h"
#ifndef MIBFLOW_WINDOW_PCT_FILE
#define MIBFLOW_WINDOW_PCT_FILE "/mnt/app/root/mibflow_window_pct"
#endif
#ifndef MIBFLOW_WINDOW_EFF_FILE
#define MIBFLOW_WINDOW_EFF_FILE "/tmp/mibflow_window_eff"
#endif
static int g_mf_window_eff = -1;                    /* per process; tests reset it */
static int mibflow_window_pct(void)
{
    char buf[16];
    ssize_t n;
    int v = 0, fd;
    if (g_mf_window_eff >= 0) return g_mf_window_eff;
    fd = open(MIBFLOW_WINDOW_PCT_FILE, O_RDONLY);
    if (fd >= 0) {
        n = read(fd, buf, sizeof(buf) - 1);
        close(fd);
        if (n > 0) { buf[n] = 0; v = mfw_parse(buf); }
    }
    g_mf_window_eff = v;
    fd = open(MIBFLOW_WINDOW_EFF_FILE, O_WRONLY | O_CREAT | O_TRUNC, 0644);
    if (fd >= 0) { n = snprintf(buf, sizeof buf, "%d\n", v); if (write(fd, buf, (size_t)n) < 0) { } close(fd); }
    return v;
}
static int mibflow_frame_pct(void)
{
#define eff g_mf_frame_eff
    char buf[16];
    ssize_t n;
    int v = 100, fd;
    if (eff >= 0) return eff;
    fd = open(MIBFLOW_FRAME_PCT_FILE, O_RDONLY);
    if (fd >= 0) {
        n = read(fd, buf, sizeof(buf) - 1);
        close(fd);
        if (n > 0) { buf[n] = 0; v = atoi(buf); }
    }
    if (!mibflow_frame_valid(v)) v = 100;
    if (mibflow_window_pct()) v = 133;              /* 1.0.3-beta7: the window mode needs 1920x724 */
    eff = v;
    fd = open(MIBFLOW_FRAME_TMP "eff", O_WRONLY | O_CREAT | O_TRUNC, 0644);
    if (fd >= 0) { n = snprintf(buf, sizeof buf, "%d\n", v); if (write(fd, buf, (size_t)n) < 0) { } close(fd); }
    return eff;
#undef eff
}
static int mibflow_frame_w(void) { switch (mibflow_frame_pct()) { case 115: return 1656; case 125: return 1800; case 133: return 1920; default: return 1440; } }
static int mibflow_frame_h(void) { switch (mibflow_frame_pct()) { case 115: return 624; case 125: return 678; case 133: return 724; default: return 542; } }


/* MIBFlow 2.7.1 TEST "map zones" (CarPlay safe areas).  r = {x, y, w, h} on the 1440x542 canvas
 * (Sport already includes its 476 px shift).  /mnt/app/root/mibflow_safe_<name> ("x y w h", name =
 * wide|classic|sport, copied from the SD card by GEM) replaces the rect when it lies inside the
 * canvas and is at least 160x120; otherwise mibflow_safe_low.on moves the rect MIBFLOW_ZONE_LOW_PX (48 or 32) px down (the car
 * marker sits lower -> more road ahead), clipped to the canvas.  Returns 0 std, 1 low, 2 file. */
/* 1.0 beta3: 112 px put the car marker under the AA caption in the car; 1.0 beta5: 48 and 32 px are the two levels
 * (80 px did not work in the car).  mibflow_safe_lower.on keeps its old name but now means the SMALLER shift. */
#ifndef MIBFLOW_ZONE_LOW_PX
#define MIBFLOW_ZONE_LOW_PX 48       /* beta3: mibflow_safe_low.on = a little lower */
#define MIBFLOW_ZONE_LOWER_PX 32     /* beta5: mibflow_safe_lower.on = a little lower (32 px) */
#endif
#ifndef MIBFLOW_SAFE_DIR
#define MIBFLOW_SAFE_DIR "/mnt/app/root/"
#endif
/* strict "x y w h": four decimal numbers 0..9999, separated by spaces/tabs, optional trailing
 * newline/spaces, nothing else (no sign, no overflow: at most 4 digits each). */
static int mibflow_safe_parse(const char *b, int v[4])
{
    int i, d;
    for (i = 0; i < 4; ++i) {
        while (*b == ' ' || *b == '\t') ++b;
        if (*b < '0' || *b > '9') return 0;
        v[i] = 0;
        for (d = 0; *b >= '0' && *b <= '9'; ++d, ++b) {
            if (d >= 4) return 0;
            v[i] = v[i] * 10 + (*b - '0');
        }
    }
    while (*b == ' ' || *b == '\t' || *b == '\r' || *b == '\n') ++b;
    return *b == 0;
}

static int mibflow_safe_adjust(const char *name, int r[4])
{
    char path[96], buf[64];
    int v[4], fd;
    ssize_t n;
    snprintf(path, sizeof(path), MIBFLOW_SAFE_DIR "mibflow_safe_%s", name);
    fd = open(path, O_RDONLY);
    if (fd >= 0) {
        n = read(fd, buf, sizeof(buf) - 1);
        close(fd);
        if (n > 0) {
            buf[n] = 0;
            /* each value bounded first, then sizes checked by subtraction (no int overflow) */
            if (mibflow_safe_parse(buf, v) &&
                v[0] <= 1440 && v[1] <= 542 && v[2] >= 160 && v[3] >= 120 &&
                v[2] <= 1440 - v[0] && v[3] <= 542 - v[1]) {
                r[0] = v[0] & ~1; r[1] = v[1] & ~1; r[2] = v[2] & ~1; r[3] = v[3] & ~1;
                return 2;
            }
        }
    }
    if (access(MIBFLOW_SAFE_DIR "mibflow_safe_low.on", F_OK) == 0) {
        r[1] += access(MIBFLOW_SAFE_DIR "mibflow_safe_lower.on", F_OK) == 0 ? MIBFLOW_ZONE_LOWER_PX : MIBFLOW_ZONE_LOW_PX;
        if (r[1] > 542 - 120) r[1] = 542 - 120;
        if (r[3] > 542 - r[1]) r[3] = (542 - r[1]) & ~1;
        return 1;
    }
    return 0;
}

static const char *mibflow_safe_mode(void)
{
    static const char *names[3] = { "std", "low", "file" };
    int r[4] = { 330, 88, 780, 294 };
    return names[mibflow_safe_adjust("wide", r)];
}

/* MIBFlow 2.2.0 etap 3: ONE log line per CarPlay session with the MIBFlow settings that act on the
 * cluster.  Logged at WARN: the car records only WARN (INFO needs /mnt/app/carplay_verbose), and
 * two density tests were lost because their line was INFO.  Reads the same marker files the code
 * uses; never changes anything. */
#ifndef MIBFLOW_ROOT
#define MIBFLOW_ROOT "/mnt/app/root"
#endif
static int mf_diag_word(const char *path, char *out, size_t n)
{
    ssize_t r;
    int fd = open(path, O_RDONLY);
    if (fd < 0 || n == 0) { if (fd >= 0) close(fd); return 0; }
    r = read(fd, out, n - 1);
    close(fd);
    if (r <= 0) { out[0] = 0; return 0; }
    out[r] = 0;
    out[strcspn(out, "\r\n")] = 0;
    return 1;
}
static void mibflow_settings_summary(char *out, size_t n)
{
    char rel[64] = "?", surf[16] = "-", mo[16] = "top";
    mf_diag_word(MIBFLOW_ROOT "/hooks/mibflow_variant.txt", rel, sizeof(rel));
    mf_diag_word(MIBFLOW_ROOT "/mibr-carplay111-nav.surface", surf, sizeof(surf));
    mf_diag_word(MIBFLOW_ROOT "/mibflow_map_only_url", mo, sizeof(mo));
    snprintf(out, n, "release=%s; frame=%d%%; window=%d%%; safe=%s; phys=%d%%; sport_shift=%s; small_cards=%s; surface=%s; map_only=%s; "
             "view_refresh=%s; fast_off=%s",
             rel, mibflow_frame_pct(), mibflow_window_pct(), mibflow_safe_mode(), mibflow_phys_pct(),
             access(MIBFLOW_ROOT "/mibflow_sport_shift.off", F_OK) == 0 ? "off" : "on",
             access(MIBFLOW_ROOT "/mibflow_small_cards.off", F_OK) == 0 ? "map-only" : "luka",
             surf, mo,
             access(MIBFLOW_ROOT "/mibflow_view_refresh.off", F_OK) == 0 ? "off" : "on",
             access(MIBFLOW_ROOT "/mibflow_fast_guidance_off.on", F_OK) == 0 ? "on" : "off");
}
