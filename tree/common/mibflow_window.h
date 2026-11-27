/* MIBFlow 1.0.3-beta7 "map in the window" (Dawid 2026-11-27: +33 % is too little for Yanosik).
 *
 * Shared by the hook (what the phone is told) and altscreen_render (where the picture goes), so both
 * sides always use the same numbers.  Pure integer math, no I/O.
 *
 * Why: the phone draws its map at a fixed density, so the only way to get more map is a bigger
 * canvas.  The MMI decoder stops at 1920 px wide (2016x758 never started), so a 1920x724 canvas
 * squeezed into the WHOLE 1440x542 panel is +33 % at most.  In the Classic (big gauges) and Sport
 * views most of the panel is behind the gauges, so most of that extra map was hidden.  Here the
 * whole 1920x724 canvas goes into the VISIBLE window only:
 *
 *   level L (percent) = how much more map than standard (1 phone px = 1 panel px at 1440x542).
 *   destination on the panel = canvas / (L/100), centred on the window centre.
 *
 * The wide view (small gauges) keeps the full panel, i.e. 1920 -> 1440 = 133 %.
 * Levels: 150, 175, 200 (exactly half: sharpest GPU downscale), 240 (largest that still fills the
 * 300 px between the top and bottom bars: 724 * 100 / 240 = 301).
 *
 * Views: MFW_VIEW_WIDE 0 (fullscreen viewArea), MFW_VIEW_SPORT 1, MFW_VIEW_CLASSIC 2 - the same
 * order as the hook's viewAreas array. */
#ifndef MIBFLOW_WINDOW_H
#define MIBFLOW_WINDOW_H

#define MFW_VIEW_WIDE    0
#define MFW_VIEW_SPORT   1
#define MFW_VIEW_CLASSIC 2

#define MFW_PANEL_W 1440
#define MFW_PANEL_H 542

/* window centres on the panel: Classic = between the two big gauges (safe x 540..900), Sport = the
 * small window left of the rev counter (safe x 108..456); both between the bars (y 88..382). */
#define MFW_CLASSIC_CX 720
#define MFW_SPORT_CX   282
#define MFW_WINDOW_CY  235

static int mfw_valid(int level)
{
    return level == 150 || level == 175 || level == 200 || level == 240;
}

static int mfw_center_x(int view)
{
    return view == MFW_VIEW_SPORT ? MFW_SPORT_CX : MFW_CLASSIC_CX;
}

/* where the decoded fw x fh canvas goes on the panel (top-left origin): r = {x, y, w, h}.
 * Returns 0 (and the full panel) for the wide view or an invalid level. */
static int mfw_dest(int view, int level, int fw, int fh, int r[4])
{
    if (view == MFW_VIEW_WIDE || !mfw_valid(level) || fw <= 0 || fh <= 0) {
        r[0] = 0; r[1] = 0; r[2] = MFW_PANEL_W; r[3] = MFW_PANEL_H;
        return 0;
    }
    r[2] = (fw * 100 + level / 2) / level;
    r[3] = (fh * 100 + level / 2) / level;
    r[0] = mfw_center_x(view) - r[2] / 2;
    r[1] = MFW_WINDOW_CY - r[3] / 2;
    return 1;
}

static int mfw_clamp(int v, int lo, int hi) { return v < lo ? lo : (v > hi ? hi : v); }

/* a panel rect (x, y, w, h) of the Sport / Classic window -> the same place on the fw x fh phone
 * canvas.  Clipped to the canvas, even numbers (like the hook's other rects). */
static void mfw_to_phone(int view, int level, int fw, int fh, const int in[4], int out[4])
{
    int cx = mfw_center_x(view);
    long x0 = (long)(in[0] - cx) * level / 100 + fw / 2;
    long y0 = (long)(in[1] - MFW_WINDOW_CY) * level / 100 + fh / 2;
    long x1 = (long)(in[0] + in[2] - cx) * level / 100 + fw / 2;
    long y1 = (long)(in[1] + in[3] - MFW_WINDOW_CY) * level / 100 + fh / 2;
    int a = mfw_clamp((int)x0, 0, fw), b = mfw_clamp((int)y0, 0, fh);
    int c = mfw_clamp((int)x1, 0, fw), d = mfw_clamp((int)y1, 0, fh);
    out[0] = a & ~1;
    out[1] = b & ~1;
    out[2] = (c - out[0]) & ~1;
    out[3] = (d - out[1]) & ~1;
}

/* parse the marker text ("200\n"); anything else = 0 (off) */
static int mfw_parse(const char *s)
{
    int v = 0, n = 0;
    while (*s == ' ' || *s == '\t') ++s;
    while (*s >= '0' && *s <= '9' && n < 4) { v = v * 10 + (*s - '0'); ++s; ++n; }
    while (*s == ' ' || *s == '\t' || *s == '\r' || *s == '\n') ++s;
    if (*s || n == 0) return 0;
    return mfw_valid(v) ? v : 0;
}

#endif
