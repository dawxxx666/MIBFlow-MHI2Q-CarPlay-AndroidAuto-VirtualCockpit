/* Host test for maneuver_render/mibflow_menu.c with a recording fake GLES2.
 * Dumps the uploaded 210x153 texture (premultiplied RGBA) for each case so the
 * Python side can compare it with qmenu_bake.render(). */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <GLES2/gl2.h>
#include "protocol.h"
#include "mibflow_menu.h"

int render_window_fbo(void) { return 7; }

static int bound_fbo = 3, tex2d = 11, active = GL_TEXTURE0, prog = 5, draws, fbo_at_draw = -1;
static float last_q[24];
static const void *pos_ptr;
static FILE *dump;

GLuint glCreateShader(GLenum t) { (void)t; return 1; }
void glShaderSource(GLuint s, GLsizei n, const char **src, const GLint *l) { (void)s; (void)n; (void)src; (void)l; }
void glCompileShader(GLuint s) { (void)s; }
void glGetShaderiv(GLuint s, GLenum p, GLint *v) { (void)s; (void)p; *v = 1; }
void glDeleteShader(GLuint s) { (void)s; }
GLuint glCreateProgram(void) { return 42; }
void glAttachShader(GLuint p, GLuint s) { (void)p; (void)s; }
void glLinkProgram(GLuint p) { (void)p; }
void glGetProgramiv(GLuint p, GLenum e, GLint *v) { (void)p; (void)e; *v = 1; }
void glDeleteProgram(GLuint p) { (void)p; }
int glGetAttribLocation(GLuint p, const char *n) { (void)p; return strcmp(n, "a_pos") ? 1 : 0; }
int glGetUniformLocation(GLuint p, const char *n) { (void)p; (void)n; return 0; }
void glGenTextures(GLsizei n, GLuint *t) { (void)n; *t = 99; }
void glGetIntegerv(GLenum p, GLint *v) {
    switch (p) {
    case GL_FRAMEBUFFER_BINDING: *v = bound_fbo; break;
    case GL_ACTIVE_TEXTURE: *v = active; break;
    case GL_TEXTURE_BINDING_2D: *v = tex2d; break;
    case GL_CURRENT_PROGRAM: *v = prog; break;
    case GL_VIEWPORT: v[0] = 0; v[1] = 0; v[2] = 525; v[3] = 290; break;
    default: *v = 0;
    }
}
GLboolean glIsEnabled(GLenum c) { return c == GL_DEPTH_TEST || c == GL_BLEND; }
void glActiveTexture(GLenum t) { active = (int)t; }
void glBindTexture(GLenum t, GLuint x) { (void)t; tex2d = (int)x; }
void glPixelStorei(GLenum p, GLint v) { (void)p; (void)v; }
void glTexParameteri(GLenum t, GLenum p, GLint v) { (void)t; (void)p; (void)v; }
void glTexImage2D(GLenum t, GLint l, GLenum i, GLsizei w, GLsizei h, GLint b, GLenum f, GLenum ty, const void *px) {
    (void)t; (void)l; (void)i; (void)b; (void)f; (void)ty;
    fwrite(px, 1, (size_t)w * h * 4, dump);
}
void glBindFramebuffer(GLenum t, GLuint f) { (void)t; bound_fbo = (int)f; }
void glBindBuffer(GLenum t, GLuint b) { (void)t; (void)b; }
void glViewport(GLint x, GLint y, GLsizei w, GLsizei h) { (void)x; (void)y; (void)w; (void)h; }
void glDisable(GLenum c) { (void)c; }
void glEnable(GLenum c) { (void)c; }
void glClearColor(GLfloat r, GLfloat g, GLfloat b, GLfloat a) { (void)r; (void)g; (void)b; (void)a; }
void glClear(GLbitfield m) { (void)m; }
void glUseProgram(GLuint p) { prog = (int)p; }
void glUniform1i(GLint l, GLint v) { (void)l; (void)v; }
void glVertexAttribPointer(GLuint i, GLint s, GLenum t, GLboolean n, GLsizei st, const void *p) { (void)s; (void)t; (void)n; (void)st; if (i == 0) pos_ptr = p; }
void glEnableVertexAttribArray(GLuint i) { (void)i; }
void glDisableVertexAttribArray(GLuint i) { (void)i; }
void glDrawArrays(GLenum m, GLint f, GLsizei c) { (void)m; (void)f; (void)c; draws++; fbo_at_draw = bound_fbo; memcpy(last_q, pos_ptr, sizeof(last_q)); }
GLenum glGetError(void) { return GL_NO_ERROR; }

static int pkt5(int vis, int row, int map, int g, int c, unsigned tok, int framed, int layout, int align, int far, int rows);
static int pkt(int vis, int row, int map, int g, int c, unsigned tok, int framed, int layout) {
    return pkt5(vis, row, map, g, c, tok, framed, layout, 1, 0, 0);
}
static int pkt5(int vis, int row, int map, int g, int c, unsigned tok, int framed, int layout, int align, int far, int rows) {
    cr_cmd_t k; memset(&k, 0, sizeof(k)); k.cmd = CMD_MIBFLOW_MENU;
    k.payload[0] = vis; k.payload[1] = row; k.payload[2] = map; k.payload[3] = g; k.payload[4] = c;
    k.payload[5] = tok >> 24; k.payload[6] = tok >> 16; k.payload[7] = tok >> 8; k.payload[8] = tok;
    k.payload[9] = framed; k.payload[10] = layout; k.payload[11] = align; k.payload[12] = far; k.payload[13] = rows;
    return mf_menu_command(&k);
}

int main(void) {
    int fails = 0, r;
#define CHECK(c, m) do { if (!(c)) { printf("FAIL %s\n", m); fails++; } else printf("ok %s\n", m); } while (0)
    dump = fopen("dump.rgba", "wb");
    r = pkt(1, 0, 0, 0, 1, 7, 1, 0);
    CHECK((r & MFM_BARRIER) && (r & MFM_REDRAW) && mf_menu_visible() && mf_menu_needs_draw(), "new token -> barrier + redraw");
    CHECK(mf_menu_draw(328, 181) == 0 && draws == 1, "framed native drawn");
    CHECK(fbo_at_draw == 7 && bound_fbo == 3 && tex2d == 11 && prog == 5 && active == GL_TEXTURE0, "drawn into window fbo, GL state restored");
    CHECK(last_q[0] == -1.0f && last_q[1] == 1.0f, "native layout at surface origin");
    CHECK(!mf_menu_needs_draw(), "clean after draw");
    r = pkt(1, 2, 1, 1, 0, 7, 0, 0);
    CHECK(!(r & MFM_BARRIER) && (r & MFM_REDRAW), "same token row change -> redraw, no barrier");
    CHECK(mf_menu_draw(328, 181) == 0, "floating native drawn");
    r = pkt(1, 1, 0, 2, 1, 8, 0, 1);
    CHECK(r & MFM_BARRIER, "new token -> barrier");
    CHECK(mf_menu_draw(328, 181) == 0, "floating scaled drawn");
    CHECK(last_q[0] > -1.0f && last_q[1] < 1.0f, "scaled layout centred");
    /* 2.1.0: five rows, scrolling (dumps 3..5) */
    r = pkt5(1, 0, 0, 0, 1, 9, 1, 0, 1, 1, 5);
    CHECK(r & MFM_BARRIER && mf_menu_draw(328, 181) == 0, "5 rows, row 0 (framed)");
    r = pkt5(1, 3, 0, 0, 1, 9, 0, 0, 2, 0, 5);
    CHECK(mf_menu_draw(328, 181) == 0, "5 rows, row 3 (floating, scrolled)");
    r = pkt5(1, 4, 1, 1, 0, 9, 0, 0, 0, 1, 5);
    CHECK(mf_menu_draw(328, 181) == 0, "5 rows, row 4 (floating, scrolled to the end)");
    r = pkt5(1, 4, 0, 0, 0, 9, 1, 0, 1, 0, 3);
    CHECK(mf_menu_draw(328, 181) == 0, "3-row Java: row 4 clamped to 0");
    r = pkt(0, 0, 0, 0, 0, 0, 0, 0);
    CHECK((r & MFM_BARRIER) && (r & MFM_HIDDEN) && !mf_menu_visible(), "hide -> barrier + hidden");
    r = pkt(0, 0, 0, 0, 0, 0, 0, 0);
    CHECK((r & MFM_BARRIER) && !(r & MFM_HIDDEN), "hide while hidden -> barrier only");
    fclose(dump);
    printf("%s (%d failures)\n", fails ? "FAILED" : "PASS menu host test", fails);
    return fails != 0;
}
