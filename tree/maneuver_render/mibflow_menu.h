/* MIBFlow Quick Menu v3 ("red") for maneuver_render - packet type 0x09.
 * Copyright (c) 2026 MIBFlow. GPL-3.0-or-later (as the LuKa tree it extends). */
#ifndef MIBFLOW_MENU_H
#define MIBFLOW_MENU_H
/* build id reported by the running red maneuver_render (/tmp/mibflow_maneuver_variant) */
#define MIBFLOW_MR_BUILD "MIBFlow 1.0.2-beta15 red (LuKa 11-11 + menu)"
#include "protocol.h"

#define CMD_MIBFLOW_MENU 0x09   /* reuses a retired scene-road id; see protocol.h */

/* mf_menu_command() result bits */
#define MFM_REDRAW   1   /* menu content changed: redraw */
#define MFM_BARRIER  2   /* new token or hide: Java expects EVT_FRAME_CLEARED now */
#define MFM_HIDDEN   4   /* menu went away: maneuver presentation resumes */

int  mf_menu_command(const cr_cmd_t *cmd);
int  mf_menu_visible(void);
int  mf_menu_needs_draw(void);
void mf_menu_mark_dirty(void);
void mf_menu_reset(void);   /* Java link lost: drop the menu */
/* Draws the menu straight into the window (no SSAA), restores the GL state the
 * maneuver renderer relies on.  0 = drawn. */
int  mf_menu_draw(int fb_w, int fb_h);
#endif
