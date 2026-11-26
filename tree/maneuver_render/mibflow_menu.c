/* MIBFlow Quick Menu v3 ("red") - drawn by maneuver_render on plane 98.
 *
 * Packet 0x09 (48 bytes, Java RendererServer.publishMibflowMenu):
 *   [2] visible  [3] selected row 0..2  [4] map 0 phone / 1 audi
 *   [5] guidance 0 VC+HUD / 1 off / 2 HUD-only   [6] cards 0 off / 1 on
 *   [7..10] token (BE)   [11] framed (Audi KDK window visible)   [12] layout 0 native / 1 scaled
 *   2.1.0: [13] map position 0 left / 1 centre / 2 right   [14] when far 0 next turn / 1 road
 *          [15] rows 3 or 5 (0 = 3, older Java); [3] selected row 0..rows-1.
 *   Five rows scroll: three are visible, the window keeps the selection visible.
 *   2.7.2: [24] == 0xA5 -> [16..23] global row ids of the list (rows = [15], 2..6; ids 0 map,
 *          1 arrows, 2 cards, 3 card position, 4 when far, 5 theme, 6 size, 7 map layout),
 *          [25] theme 0 auto / 1 day / 2 night, [26] size 0..2, [27] map layout 0 std / 1 lower.
 *          Without the 0xA5 flag (older Java) the ids are 0..rows-1 as before.
 *   1.0.2-beta14: [26] Android Auto zoom 0..4 (105/125/150/180/220 dpi), [30] notice 1 = an
 *          Android Auto reconnect is pending (zoom changed): a two-line note over the footer.
 * Contract (identical to the MIBFlow 1.3.x renderer):
 *   - a NEW token or a hide is a barrier: EVT_FRAME_CLEARED, then FRAME_READY after the
 *     first swapped menu frame;  same-token updates just redraw.
 * Everything visible is pre-rendered (qmenu_bake.py): one base bitmap per variant/lang/scroll
 * position, one sprite per row (normal/selected) and right-aligned value sprites, composed
 * on the CPU into one 210x153 texture and drawn
 * 1:1 (NEAREST) - no font rendering and no SSAA blur on the head unit.
 *
 * Copyright (c) 2026 MIBFlow. GPL-3.0-or-later (as the LuKa tree it extends). */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <limits.h>
#include "gl_compat.h"
#include "mibflow_menu.h"
#include "mibflow_menu_assets.h"
#include "render.h"

#define STB_IMAGE_IMPLEMENTATION
#define STB_IMAGE_STATIC
#define STBI_ONLY_PNG
#define STBI_NO_STDIO
#define STBI_NO_LINEAR
#define STBI_NO_HDR
#define STBI_NO_THREAD_LOCALS
#pragma GCC diagnostic ignored "-Wunused-function"
#include "../hook/coverart/stb_image.h"

#define MF_LANG_EN_MARKER "/mnt/app/root/mibflow_lang.en"
#define MF_SURF_W 328
#define MF_SURF_H 180

static struct {
    int visible, row, map, guidance, cards, framed, layout, lang, align, far, rows;
    int theme, size, zone, smallview, extras, notice, ids[MFQ_NROWS];
    unsigned token;
    int dirty;
} M;

static GLuint g_prog, g_tex;
static GLint g_attr_pos = -1, g_attr_uv = -1, g_uni_tex = -1;
static unsigned char *g_base_cache[2 * 2 * MFQ_NBASES];
static unsigned char *g_row_cache[2 * MFQ_NROWS * 2];
static unsigned char *g_val_cache[2 * MFQ_NVALS * 2];
static unsigned char *g_note_cache[2];
static unsigned char g_canvas[MFQ_W * MFQ_H * 4];

int mf_menu_visible(void) { return M.visible; }
int mf_menu_needs_draw(void) { return M.visible && M.dirty; }
void mf_menu_mark_dirty(void) { M.dirty = 1; }
void mf_menu_reset(void) { M.visible = 0; M.token = 0; M.dirty = 0; }

int mf_menu_command(const cr_cmd_t *cmd)
{
    const uint8_t *p = cmd->payload;   /* payload[i] == packet byte i+2 */
    int visible = p[0] ? 1 : 0;
    unsigned token = ((unsigned)p[5] << 24) | ((unsigned)p[6] << 16) | ((unsigned)p[7] << 8) | p[8];
    int r = 0;
    if (!visible) {
        if (M.visible) r |= MFM_HIDDEN;
        r |= MFM_BARRIER;              /* Java sent this one with clear=true */
        M.visible = 0; M.token = 0; M.dirty = 0;
        fprintf(stderr, "mibflow_menu: presentation=hidden\n");
        return r;
    }
    if (!M.visible || token != M.token) {
        r |= MFM_BARRIER;
        M.lang = access(MF_LANG_EN_MARKER, F_OK) == 0 ? 1 : 0;
    }
    M.visible = 1;
    M.token = token;
    if (p[22] == 0xA5 && p[13] >= 2 && p[13] <= 8) {          /* 2.7.2: row ids (beta3: up to 8) */
        int i, ok = 1;
        for (i = 0; i < p[13]; ++i) if (p[14 + i] >= MFQ_NROWS) ok = 0;
        if (ok) {
            M.rows = p[13];
            for (i = 0; i < M.rows; ++i) M.ids[i] = p[14 + i];
        } else {
            M.rows = 2; M.ids[0] = 0; M.ids[1] = 1;
        }
    } else {
        int i;
        M.rows = p[13] == 5 ? 5 : (p[13] == 2 ? 2 : 3);   /* 2.6.0: 2 = Android Auto menu */
        for (i = 0; i < M.rows; ++i) M.ids[i] = i;
    }
    M.theme = p[23] < 3 ? p[23] : 0;
    M.size = p[24] < 5 ? p[24] : 1;          /* 1.0.2-beta14: 5 zoom levels, 1 = standard */
    M.zone = p[25] ? 1 : 0;
    M.smallview = p[26] < 4 ? p[26] : 1;     /* beta3: small VC view map/centre/left/right */
    M.extras = p[27] < 2 ? p[27] : 0;        /* beta5: extras = more map standard / +33 % */
    M.notice = p[28] == 1;                   /* 1.0.2-beta14: Android Auto reconnect pending */
    M.row = p[1] < M.rows ? p[1] : 0;
    M.map = p[2] ? 1 : 0;
    M.guidance = p[3] < 3 ? p[3] : 0;
    M.cards = p[4] ? 1 : 0;
    M.framed = p[9] ? 1 : 0;
    M.layout = p[10] ? 1 : 0;
    M.align = p[11] < 3 ? p[11] : 1;
    M.far = p[12] ? 1 : 0;
    M.dirty = 1;
    r |= MFM_REDRAW;
    if (r & MFM_BARRIER)
        fprintf(stderr, "mibflow_menu: presentation=%s/%s token=%u lang=%s\n",
                M.framed ? "framed" : "floating", M.layout ? "scaled" : "native",
                token, M.lang ? "en" : "pl");
    return r;
}

static unsigned char *decode(const unsigned char *png, unsigned len, int want_w, int want_h)
{
    int w = 0, h = 0, n = 0;
    unsigned char *px;
    if (len > INT_MAX) return NULL;
    px = stbi_load_from_memory(png, (int)len, &w, &h, &n, 4);
    if (px && (w != want_w || h != want_h)) { stbi_image_free(px); px = NULL; }
    if (!px) fprintf(stderr, "mibflow_menu: asset decode FAILED\n");
    return px;
}

/* straight-alpha "over" of a sprite onto the straight-alpha canvas */
static void blit_over(const unsigned char *src, int sw, int sh, int dx, int dy)
{
    int x, y;
    for (y = 0; y < sh; ++y) {
        int ty = dy + y;
        if (ty < 0 || ty >= MFQ_H) continue;
        for (x = 0; x < sw; ++x) {
            int tx = dx + x;
            const unsigned char *s = src + (y * sw + x) * 4;
            unsigned char *d;
            unsigned sa, da, oa, k;
            if (tx < 0 || tx >= MFQ_W || s[3] == 0) continue;
            d = g_canvas + (ty * MFQ_W + tx) * 4;
            sa = s[3]; da = d[3];
            oa = sa + da * (255 - sa) / 255;
            if (oa == 0) continue;
            for (k = 0; k < 3; ++k)
                d[k] = (unsigned char)((s[k] * sa + d[k] * da * (255 - sa) / 255) / oa);
            d[3] = (unsigned char)oa;
        }
    }
}

static int window_start(void)
{
    int ws;
    if (M.rows <= 3) return 0;
    ws = M.row - 1;
    if (ws < 0) ws = 0;
    if (ws > M.rows - 3) ws = M.rows - 3;
    return ws;
}

/* base bitmap k (qmenu_bake.BASE_LIST): 0..2 = 5 rows ws 0..2, 3..6 = 6 rows ws 0..3, 7 = no scroll bar, 8..13 = 8 rows ws 0..5,
 * 1.0.2-beta10: 14..15 = 4 rows ws 0..1 (Android Auto), 16..20 = 7 rows ws 0..4 (CarPlay) */
static int base_index(int ws)
{
    if (M.rows <= 3) return 7;
    if (M.rows == 4) return 14 + (ws > 1 ? 1 : ws);
    if (M.rows == 7) return 16 + (ws > 4 ? 4 : ws);
    if (M.rows <= 5) return ws > 2 ? 2 : ws;
    if (M.rows == 6) return 3 + (ws > 3 ? 3 : ws);
    return 8 + (ws > 5 ? 5 : ws);                /* 7 or 8 rows: bases 8..13 (qmenu_bake.BASE_LIST) */
}

static int compose(void)
{
    int ws = window_start();
    int first = ws;
    int bi = ((M.framed ? 0 : 1) * 2 + M.lang) * MFQ_NBASES + base_index(ws);
    int vals[MFQ_NROWS], slot, i;
    if (!g_base_cache[bi]) g_base_cache[bi] = decode(MFQ_BASES[bi], MFQ_BASES_LEN[bi], MFQ_W, MFQ_H);
    if (!g_base_cache[bi]) return -1;
    memcpy(g_canvas, g_base_cache[bi], sizeof(g_canvas));
    vals[0] = MFQ_VALUE_BASE[0] + M.map;      /* value ids: see qmenu_bake.VALUE_BASE */
    vals[1] = MFQ_VALUE_BASE[1] + M.guidance;
    vals[2] = MFQ_VALUE_BASE[2] + M.cards;
    vals[3] = MFQ_VALUE_BASE[3] + M.align;
    vals[4] = MFQ_VALUE_BASE[4] + M.far;
    vals[5] = MFQ_VALUE_BASE[5] + M.theme;
    vals[6] = MFQ_VALUE_BASE[6] + M.size;
    vals[7] = MFQ_VALUE_BASE[7] + M.zone;
    vals[8] = MFQ_VALUE_BASE[8] + M.smallview;
    vals[9] = MFQ_VALUE_BASE[9] + M.extras;
    for (slot = 0; slot < 3; ++slot) {
        int pos = first + slot, on = pos == M.row, r;
        if (pos >= M.rows) continue;               /* 2-row menu: third slot stays empty */
        r = M.ids[pos];
        int ri = (M.lang * MFQ_NROWS + r) * 2 + on;
        int vi = (M.lang * MFQ_NVALS + vals[r]) * 2 + on;
        if (!g_row_cache[ri]) g_row_cache[ri] = decode(MFQ_ROWS[ri], MFQ_ROWS_LEN[ri], MFQ_W, MFQ_ROW_SPR_H);
        if (!g_val_cache[vi]) g_val_cache[vi] = decode(MFQ_VALS[vi], MFQ_VALS_LEN[vi], MFQ_SPR_W, MFQ_SPR_H);
        if (!g_row_cache[ri] || !g_val_cache[vi]) return -1;
        blit_over(g_row_cache[ri], MFQ_W, MFQ_ROW_SPR_H, 0, MFQ_ROW_Y[slot]);
        blit_over(g_val_cache[vi], MFQ_SPR_W, MFQ_SPR_H, MFQ_VALUE_RIGHT - MFQ_SPR_W, MFQ_ROW_Y[slot]);
    }
    if (M.notice) {                                /* 1.0.2-beta14: over the footer */
        if (!g_note_cache[M.lang]) g_note_cache[M.lang] = decode(MFQ_NOTES[M.lang], MFQ_NOTES_LEN[M.lang], MFQ_W, MFQ_NOTE_H);
        if (!g_note_cache[M.lang]) return -1;
        blit_over(g_note_cache[M.lang], MFQ_W, MFQ_NOTE_H, 0, MFQ_NOTE_Y);
    }
    /* the plane is composited premultiplied (as LuKa's own output) */
    for (i = 0; i < MFQ_W * MFQ_H; ++i) {
        unsigned char *d = g_canvas + i * 4;
        unsigned a = d[3];
        d[0] = (unsigned char)(d[0] * a / 255);
        d[1] = (unsigned char)(d[1] * a / 255);
        d[2] = (unsigned char)(d[2] * a / 255);
    }
    return 0;
}

static GLuint shader(GLenum type, const char *src)
{
    GLuint s = glCreateShader(type);
    GLint ok = 0;
    if (!s) return 0;
    glShaderSource(s, 1, &src, NULL);
    glCompileShader(s);
    glGetShaderiv(s, GL_COMPILE_STATUS, &ok);
    if (!ok) { fprintf(stderr, "mibflow_menu: shader compile FAILED\n"); glDeleteShader(s); return 0; }
    return s;
}

static int gl_setup(void)
{
    static const char *vs =
        "attribute vec2 a_pos;\n"
        "attribute vec2 a_uv;\n"
        "varying vec2 v_uv;\n"
        "void main(){ gl_Position=vec4(a_pos,0.0,1.0); v_uv=a_uv; }\n";
    static const char *fs =
        SHADER_PRECISION
        "uniform sampler2D u_tex;\n"
        "varying vec2 v_uv;\n"
        "void main(){ gl_FragColor=texture2D(u_tex,v_uv); }\n";
    GLuint v, f;
    GLint ok = 0;
    if (g_prog) return 0;
    v = shader(GL_VERTEX_SHADER, vs);
    f = shader(GL_FRAGMENT_SHADER, fs);
    if (!v || !f) return -1;
    g_prog = glCreateProgram();
    glAttachShader(g_prog, v);
    glAttachShader(g_prog, f);
    glLinkProgram(g_prog);
    glGetProgramiv(g_prog, GL_LINK_STATUS, &ok);
    glDeleteShader(v);
    glDeleteShader(f);
    if (!ok) { fprintf(stderr, "mibflow_menu: program link FAILED\n"); glDeleteProgram(g_prog); g_prog = 0; return -1; }
    g_attr_pos = glGetAttribLocation(g_prog, "a_pos");
    g_attr_uv = glGetAttribLocation(g_prog, "a_uv");
    g_uni_tex = glGetUniformLocation(g_prog, "u_tex");
    glGenTextures(1, &g_tex);
    return (g_attr_pos >= 0 && g_attr_uv >= 0 && g_uni_tex >= 0 && g_tex) ? 0 : -1;
}

int mf_menu_draw(int fb_w, int fb_h)
{
    GLint prev_fbo = 0, prev_tex = 0, prev_active = 0, prev_prog = 0, prev_buf = 0, vp[4];
    GLboolean depth, blend, scissor;
    float x0, y0, x1, y1, q[24];
    int ox, oy;
    if (!M.visible || fb_w <= 0 || fb_h <= 0) return -1;
    if (compose() != 0 || gl_setup() != 0) return -1;

    glGetIntegerv(GL_FRAMEBUFFER_BINDING, &prev_fbo);
    glGetIntegerv(GL_ACTIVE_TEXTURE, &prev_active);
    glActiveTexture(GL_TEXTURE0);
    glGetIntegerv(GL_TEXTURE_BINDING_2D, &prev_tex);
    glGetIntegerv(GL_CURRENT_PROGRAM, &prev_prog);
    glGetIntegerv(GL_ARRAY_BUFFER_BINDING, &prev_buf);
    glGetIntegerv(GL_VIEWPORT, vp);
    depth = glIsEnabled(GL_DEPTH_TEST);
    blend = glIsEnabled(GL_BLEND);
    scissor = glIsEnabled(GL_SCISSOR_TEST);

    glBindTexture(GL_TEXTURE_2D, g_tex);
    glPixelStorei(GL_UNPACK_ALIGNMENT, 1);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_NEAREST);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_NEAREST);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE);
    glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, MFQ_W, MFQ_H, 0, GL_RGBA, GL_UNSIGNED_BYTE, g_canvas);

    glBindFramebuffer(GL_FRAMEBUFFER, (GLuint)render_window_fbo());
    glBindBuffer(GL_ARRAY_BUFFER, 0);
    glViewport(0, 0, fb_w, fb_h);
    glDisable(GL_DEPTH_TEST);
    glDisable(GL_BLEND);
    glDisable(GL_SCISSOR_TEST);
    glClearColor(0.0f, 0.0f, 0.0f, 0.0f);
    glClear(GL_COLOR_BUFFER_BIT);

    /* native: the 210x153 popup crop starts at the surface origin; scaled: centre the panel
     * in the 328x180 crop that Java scales up. Pixel coordinates, top-left origin. */
    ox = M.layout ? (MF_SURF_W - MFQ_W) / 2 : 0;
    oy = M.layout ? (MF_SURF_H - MFQ_H) / 2 : 0;
    x0 = 2.0f * ox / fb_w - 1.0f;
    x1 = 2.0f * (ox + MFQ_W) / fb_w - 1.0f;
    y0 = 1.0f - 2.0f * oy / fb_h;
    y1 = 1.0f - 2.0f * (oy + MFQ_H) / fb_h;
    {
        const float v[24] = { x0, y0, 0, 0,   x1, y0, 1, 0,   x0, y1, 0, 1,
                              x0, y1, 0, 1,   x1, y0, 1, 0,   x1, y1, 1, 1 };
        memcpy(q, v, sizeof(q));
    }
    glUseProgram(g_prog);
    glUniform1i(g_uni_tex, 0);
    glVertexAttribPointer((GLuint)g_attr_pos, 2, GL_FLOAT, GL_FALSE, 16, q);
    glVertexAttribPointer((GLuint)g_attr_uv, 2, GL_FLOAT, GL_FALSE, 16, q + 2);
    glEnableVertexAttribArray((GLuint)g_attr_pos);
    glEnableVertexAttribArray((GLuint)g_attr_uv);
    glDrawArrays(GL_TRIANGLES, 0, 6);
    glDisableVertexAttribArray((GLuint)g_attr_pos);
    glDisableVertexAttribArray((GLuint)g_attr_uv);

    /* restore what the maneuver renderer relies on (texture unit 0 binding above all) */
    glBindTexture(GL_TEXTURE_2D, (GLuint)prev_tex);
    glActiveTexture((GLenum)prev_active);
    glUseProgram((GLuint)prev_prog);
    glBindBuffer(GL_ARRAY_BUFFER, (GLuint)prev_buf);
    glBindFramebuffer(GL_FRAMEBUFFER, (GLuint)prev_fbo);
    glViewport(vp[0], vp[1], vp[2], vp[3]);
    if (depth) glEnable(GL_DEPTH_TEST);
    if (blend) glEnable(GL_BLEND);
    if (scissor) glEnable(GL_SCISSOR_TEST);
    M.dirty = 0;
    {
        GLenum err = glGetError();
        if (err != GL_NO_ERROR) fprintf(stderr, "mibflow_menu: GL error 0x%x after draw\n", (unsigned)err);
    }
    return 0;
}
