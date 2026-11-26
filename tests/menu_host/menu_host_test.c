/* host test: mibflow_menu.c compose() for the 2.7.2 row-id packets; dumps canvases as raw RGBA */
#include "mibflow_menu.c"
static void dump(const char *name) {
    FILE *f = fopen(name, "wb"); fwrite(g_canvas, 1, sizeof(g_canvas), f); fclose(f);
}
static int g_small = 1, g_extras = 0, g_notice = 0;
static void pkt(int row, int n, const int *ids, int theme, int size, int zone, int framed, int newfmt) {
    cr_cmd_t c; uint8_t *p; int i;
    memset(&c, 0, sizeof(c)); p = c.payload;
    p[0] = 1; p[1] = (uint8_t)row; p[2] = 0; p[3] = 0; p[4] = 1; p[5] = 0; p[6] = 0; p[7] = 0; p[8] = 7;
    p[9] = (uint8_t)framed; p[10] = 0; p[11] = 1; p[12] = 1; p[13] = (uint8_t)n;
    if (newfmt) { for (i = 0; i < n; ++i) p[14 + i] = (uint8_t)ids[i]; p[22] = 0xA5; }
    p[23] = (uint8_t)theme; p[24] = (uint8_t)size; p[25] = (uint8_t)zone; p[26] = (uint8_t)g_small; p[27] = (uint8_t)g_extras; p[28] = (uint8_t)g_notice;
    mf_menu_command(&c);
}
int main(void) {
    int cp[8] = {0,1,2,3,4,5,8,9}, aa[5] = {0,1,5,6,7}, sel; char nm[64];
    g_small = 2; g_extras = 1;
    for (sel = 0; sel < 8; ++sel) { pkt(sel, 8, cp, 0, 1, 1, 1, 1); if (compose()) return 1; snprintf(nm, sizeof nm, "c_cp_%d.rgba", sel); dump(nm); }
    g_small = 1; g_extras = 0;
    for (sel = 0; sel < 5; ++sel) { pkt(sel, 5, aa, 1, 2, 0, 0, 1); if (compose()) return 1; snprintf(nm, sizeof nm, "c_aa_%d.rgba", sel); dump(nm); }
    { int cp7[7] = {0,1,2,3,4,5,8}, aa4[4] = {0,1,5,7};   /* 1.0.2-beta10 lists */
      g_small = 2; g_extras = 1;
      for (sel = 0; sel < 7; ++sel) { pkt(sel, 7, cp7, 0, 1, 1, 1, 1); if (compose()) return 1; snprintf(nm, sizeof nm, "c_cp7_%d.rgba", sel); dump(nm); }
      g_small = 1; g_extras = 0;
      for (sel = 0; sel < 4; ++sel) { pkt(sel, 4, aa4, 1, 2, 0, 0, 1); if (compose()) return 1; snprintf(nm, sizeof nm, "c_aa4_%d.rgba", sel); dump(nm); } }
    /* 1.0.2-beta14: zoom +3 with the reconnect notice over the footer */
    g_notice = 1;
    for (sel = 0; sel < 5; ++sel) { pkt(sel, 5, aa, 0, 4, 1, sel & 1, 1); if (compose()) return 1; snprintf(nm, sizeof nm, "c_aan_%d.rgba", sel); dump(nm); }
    g_notice = 0;
    pkt(0, 5, aa, 0, 9, 0, 1, 1); if (M.size != 1 || M.notice) return 8;   /* bad zoom -> standard */
    pkt(1, 2, aa, 0, 0, 0, 1, 0); if (compose()) return 1; dump("c_legacy2.rgba");
    if (M.rows != 2 || M.ids[1] != 1) return 2;
    pkt(0, 5, aa, 0, 0, 0, 1, 0); if (M.rows != 5 || M.ids[4] != 4) return 3;   /* old Java 5 rows */
    { int bad[5] = {0,1,10,6,7}; pkt(0, 5, bad, 0, 0, 0, 1, 1); if (M.rows != 2) return 4; }
    { int ok8[8] = {0,1,2,3,4,5,8,9}; pkt(0, 8, ok8, 0, 0, 0, 1, 1); if (M.rows != 8 || M.ids[7] != 9) return 5; }
    { int bad8[8] = {0,1,2,3,4,5,8,10}; pkt(0, 8, bad8, 0, 0, 0, 1, 1); if (M.rows != 2) return 6; }
    { int nine[8] = {0,1,2,3,4,5,8,9}; pkt(0, 9, nine, 0, 0, 0, 1, 1); if (M.rows == 9) return 7; }
    puts("menu host test: compose OK");
    return 0;
}
