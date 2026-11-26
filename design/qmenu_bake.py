#!/usr/bin/env python3
"""MIBFlow Quick Menu v4 (red, 2.1.0: 5 rows, scrolling, smaller centred title; 2.1.1: KARTY = LuKa Ukryte/Widoczne) - 210x153, two variants:
  framed   : inside the Audi KDK frame (route active) - no own border, black base
  floating : on the bare map (no frame) - own dark panel, border, cut corner, red accent
Text is pre-rendered (FreeType, hinted, 1:1) - no font rendering on the head unit.
"""
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import os, sys

W, H = 210, 153
SS = 4                                   # supersampling for shapes
FD = os.environ.get("MIBFLOW_FONTS", "/home/claude/lk_new/maneuver_render/resources/fonts/")
F_BOLD = FD + "AudiTypeSemiExtendedBold.ttf"
F_REG = FD + "AudiTypeSemiExtended.ttf"
RED = (232, 22, 38)
RED_DK = (120, 8, 16)
WHITE = (236, 238, 242)
GREY = (150, 154, 162)
DIM = (96, 100, 108)

TXT = {
    "pl": {"rows": ["MAPA VC", "STRZAŁKI", "KARTY", "POZ. KART", "GDY DALEKO", "MOTYW", "ZOOM MAPY", "UKŁAD", "MAŁY WIDOK", "DODATKI"],
           "foot": ("KLIK", "ZMIANA", "ROLKA", "NAWIGACJA"),
           "map": ["TELEFON", "AUDI"], "guid": ["VC+HUD", "WYŁ.", "HUD"], "cards": ["UKRYTE", "WIDOCZNE"],
           "align": ["LEWO", "ŚRODEK", "PRAWO"], "far": ["MANEWR", "DROGA"],
           "theme": ["AUTO", "DZIEŃ", "NOC"], "size": ["−1", "STANDARD", "+1", "+2", "+3"], "zone": ["STANDARD", "NIŻEJ"],
           "small": ["MAPA", "ŚRODEK", "LEWO", "PRAWO"], "extras": ["STANDARD", "MAPA +33%"],
           "note": ("AA POŁĄCZY SIĘ PO ZAMKNIĘCIU MENU", "NIE WRÓCI? PODŁĄCZ TELEFON JESZCZE RAZ")},
    "en": {"rows": ["VC MAP", "GUIDANCE", "MAP CARDS", "CARD POS.", "WHEN FAR", "THEME", "MAP ZOOM", "LAYOUT", "SMALL VIEW", "EXTRAS"],
           "foot": ("CLICK", "CHANGE", "ROLL", "MOVE"),
           "map": ["PHONE", "AUDI"], "guid": ["VC+HUD", "OFF", "HUD"], "cards": ["HIDDEN", "SHOWN"],
           "align": ["LEFT", "CENTER", "RIGHT"], "far": ["NEXT TURN", "ROAD"],
           "theme": ["AUTO", "DAY", "NIGHT"], "size": ["−1", "NORMAL", "+1", "+2", "+3"], "zone": ["NORMAL", "LOWER"],
           "small": ["MAP", "CENTER", "LEFT", "RIGHT"], "extras": ["NORMAL", "MAP +33%"],
           "note": ("AA RECONNECTS AFTER THE MENU", "NOT BACK? PLUG THE PHONE IN AGAIN")},
}
# value ids (shared with mibflow_menu.c): 0..1 map, 2..4 guidance, 5..6 cards, 7..9 align, 10..11 far,
# 2.7.2: 12..14 theme, 15..17 size, 18..19 map layout (zone)
# 1.0 beta3: 20..23 small view (map/centre/left/right), 24..25 extras = more map (standard / +33 %; beta5: speed limit and compass removed)
VALUE_KEYS = ["map", "guid", "cards", "align", "far", "theme", "size", "zone", "small", "extras"]
# 1.0.2-beta14: Android Auto zoom = 5 levels (105/125/150/180/220 dpi) -> 15..19; zone 20.., small 22.., extras 26..
VALUE_BASE = [0, 2, 5, 7, 10, 12, 15, 20, 22, 26]
NVALS = 28
NROWS = 10
# 2.7.2: base bitmaps per scroll position for a 5-row list (Android Auto) and a 6-row list (CarPlay):
# k 0..2 = 5 rows ws 0..2, k 3..6 = 6 rows ws 0..3, k 7 = 3-row menu without a scroll bar.
BASE_LIST = [(5, ws) for ws in range(3)] + [(6, ws) for ws in range(4)] + [(3, 3)] + [(8, ws) for ws in range(6)]   # beta3: k 8..13 = 8 rows ws 0..5
# 1.0.2-beta10: Quick Menu without the reconnecting rows -> AA 4 rows (k 14..15), CarPlay 7 rows (k 16..20)
BASE_LIST += [(4, ws) for ws in range(2)] + [(7, ws) for ws in range(5)]
NBASES = len(BASE_LIST)

class Comp:
    """ImageDraw-like proxy that alpha-composites every primitive (PIL's draw replaces RGBA)."""
    def __init__(self, img): self.img = img
    def _do(self, name, *a, **k):
        layer = Image.new("RGBA", self.img.size, (0, 0, 0, 0))
        getattr(ImageDraw.Draw(layer), name)(*a, **k)
        self.img.alpha_composite(layer)
    def polygon(self, *a, **k): self._do("polygon", *a, **k)
    def line(self, *a, **k): self._do("line", *a, **k)
    def rectangle(self, *a, **k): self._do("rectangle", *a, **k)

def font(path, px):
    return ImageFont.truetype(path, px)

def s(v):
    return int(round(v * SS))

def poly(d, pts, **kw):
    d.polygon([(s(x), s(y)) for x, y in pts], **kw)

def line(d, pts, w, fill):
    d.line([(s(x), s(y)) for x, y in pts], width=max(1, s(w)), fill=fill, joint="curve")

def icon_map(d, x, y, col):
    # folded map: three panels
    pts = [(x, y + 2), (x + 5, y), (x + 10, y + 2), (x + 15, y), (x + 15, y + 12), (x + 10, y + 14), (x + 5, y + 12), (x, y + 14)]
    line(d, pts + [pts[0]], 1.4, col)
    line(d, [(x + 5, y), (x + 5, y + 12)], 1.2, col)
    line(d, [(x + 10, y + 2), (x + 10, y + 14)], 1.2, col)

def icon_nav(d, x, y, col):
    pts = [(x + 15, y), (x + 1, y + 6.5), (x + 7.5, y + 8), (x + 9, y + 14.5)]
    line(d, pts + [pts[0]], 1.4, col)

def icon_card(d, x, y, col):
    line(d, [(x, y + 2), (x + 15, y + 2), (x + 15, y + 13), (x, y + 13), (x, y + 2)], 1.4, col)
    d.rectangle([s(x + 3), s(y + 5), s(x + 12), s(y + 10)], fill=col)

def icon_align(d, x, y, col):
    # map frame with a centred position marker
    line(d, [(x, y + 2), (x + 15, y + 2), (x + 15, y + 13), (x, y + 13), (x, y + 2)], 1.2, col)
    line(d, [(x + 7.5, y + 4), (x + 7.5, y + 11)], 1.4, col)
    line(d, [(x + 4, y + 7.5), (x + 11, y + 7.5)], 1.4, col)

def icon_far(d, x, y, col):
    # straight-ahead arrow
    line(d, [(x + 7.5, y + 14), (x + 7.5, y + 2)], 1.6, col)
    line(d, [(x + 3, y + 6.5), (x + 7.5, y + 1.5), (x + 12, y + 6.5)], 1.6, col)

def icon_theme(d, x, y, col):
    # half sun / half moon: circle with a filled right half
    line(d, [(x + 7.5 + 5.5 * __import__("math").cos(a / 12.0 * 6.2832), y + 7.5 + 5.5 * __import__("math").sin(a / 12.0 * 6.2832)) for a in range(13)], 1.3, col)
    poly(d, [(x + 7.5, y + 2), (x + 10.5, y + 3), (x + 12.6, y + 5.5), (x + 13, y + 7.5), (x + 12.6, y + 9.5), (x + 10.5, y + 12), (x + 7.5, y + 13)], fill=col)

def icon_size(d, x, y, col):
    # 1.0.2-beta14: map zoom = magnifier with a plus
    import math
    cx, cy, r = x + 6, y + 6, 5
    line(d, [(cx + r * math.cos(a / 16.0 * 6.2832), cy + r * math.sin(a / 16.0 * 6.2832)) for a in range(17)], 1.3, col)
    line(d, [(cx + 3.7, cy + 3.7), (x + 14.5, y + 14.5)], 1.8, col)
    line(d, [(cx, cy - 2.5), (cx, cy + 2.5)], 1.2, col)
    line(d, [(cx - 2.5, cy), (cx + 2.5, cy)], 1.2, col)

def icon_zone(d, x, y, col):
    # map frame with the car marker low and an up arrow (more road ahead)
    line(d, [(x, y + 1), (x + 15, y + 1), (x + 15, y + 14), (x, y + 14), (x, y + 1)], 1.2, col)
    poly(d, [(x + 7.5, y + 9), (x + 10.5, y + 13), (x + 4.5, y + 13)], fill=col)
    line(d, [(x + 7.5, y + 7.5), (x + 7.5, y + 3.5)], 1.2, col)
    line(d, [(x + 5.5, y + 5.5), (x + 7.5, y + 3.2), (x + 9.5, y + 5.5)], 1.2, col)

def icon_small(d, x, y, col):
    # small map frame with a badge in the middle
    line(d, [(x + 2, y + 2), (x + 13, y + 2), (x + 13, y + 13), (x + 2, y + 13), (x + 2, y + 2)], 1.2, col)
    d.rectangle([s(x + 5), s(y + 6), s(x + 10), s(y + 9.5)], fill=col)

def icon_extras(d, x, y, col):
    # speed-limit style ring with a plus
    import math
    line(d, [(x + 7.5 + 6 * math.cos(a / 14.0 * 6.2832), y + 7.5 + 6 * math.sin(a / 14.0 * 6.2832)) for a in range(15)], 1.3, col)
    line(d, [(x + 7.5, y + 4), (x + 7.5, y + 11)], 1.4, col)
    line(d, [(x + 4, y + 7.5), (x + 11, y + 7.5)], 1.4, col)

ICONS = [icon_map, icon_nav, icon_card, icon_align, icon_far, icon_theme, icon_size, icon_zone, icon_small, icon_extras]

def text(img, xy, t, f, col, anchor="ls"):
    ImageDraw.Draw(img).text(xy, t, font=f, fill=col + (255,), anchor=anchor)

ROWS_Y = [31, 64, 97]
RH = 30
SPR_W, SPR_H = 110, 30     # value sprite: text right edge at x=SPR_W, baseline at y=20
ROW_SPR_H = RH + 1
TITLE_PX = 14

def render_base(variant, lang, ws, n=5):
    """Background, title, footer and the scroll position ws of an n-row list (3 visible);
    n <= 3: the 3-row menu without a scroll bar."""
    T = TXT[lang]
    big = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))
    d = Comp(big)
    floating = variant == "floating"
    cut = 14
    if floating:
        body = [(0.5, 0.5), (W - cut - 0.5, 0.5), (W - 0.5, cut + 0.5), (W - 0.5, H - 0.5), (0.5, H - 0.5)]
        poly(d, body, fill=(10, 11, 14, 242))
        line(d, body + [body[0]], 1.0, (70, 74, 82, 255))
        line(d, [(1.5, 1.6), (W - cut - 1, 1.6)], 0.8, (110, 114, 122, 140))      # top sheen
    else:
        d.rectangle([0, 0, W * SS, H * SS], fill=(0, 0, 0, 255))
    ty = 24
    for i in range(140):
        a = int(255 * (1 - i / 140) ** 1.3)
        d.rectangle([s(8 + i), s(ty + 1), s(9 + i), s(ty + 2.2)], fill=RED + (a,))
    for k in range(2):
        x0 = W - (cut if floating else 6) - 34 + k * 9
        poly(d, [(x0 + 6, 7), (x0 + 11, 7), (x0 + 5, 19), (x0, 19)], fill=RED + (255,))
    if n > 3:
        # scroll bar right of the rows: track + thumb (3 of n rows visible)
        top, bot = ROWS_Y[0], ROWS_Y[-1] + RH
        d.rectangle([s(W - 4.2), s(top), s(W - 2.8), s(bot)], fill=(60, 63, 70, 255))
        span = bot - top
        t0 = top + span * ws / n
        t1 = top + span * (ws + 3) / n
        d.rectangle([s(W - 4.6), s(t0), s(W - 2.4), s(t1)], fill=RED + (255,))
    fy = 136
    for k in range(5):
        a = 255 if k == 0 else int(110 - k * 18)
        col = RED if k == 0 else (90, 92, 98)
        poly(d, [(8 + k * 7 + 4, fy), (8 + k * 7 + 8, fy), (8 + k * 7 + 4, fy + 9), (8 + k * 7, fy + 9)], fill=col + (a if k else 255,))
    img = big.resize((W, H), Image.LANCZOS)
    # title "MIBFlow": smaller, vertically centred between the top edge and the red line (y=25)
    fb, fr = font(F_BOLD, TITLE_PX), font(F_REG, TITLE_PX)
    wb = fb.getlength("MIB")
    x0, x1 = 10, 10 + int(wb) + 1
    t_top = min(fb.getbbox("MIB", anchor="ls")[1], fr.getbbox("Flow", anchor="ls")[1])
    t_bot = max(fb.getbbox("MIB", anchor="ls")[3], fr.getbbox("Flow", anchor="ls")[3])
    base = int(round(12.5 - (t_top + t_bot) / 2.0))    # baseline so the ink box centre sits at y=12.5
    text(img, (x0, base), "MIB", fb, WHITE)
    text(img, (x1, base), "Flow", fr, WHITE)
    k1, v1, k2, v2 = T["foot"]
    parts = [(k1 + ":", WHITE), (" " + v1 + "  ", GREY), (k2 + ":", WHITE), (" " + v2, GREY)]
    for px in (8, 7):
        f9 = font(F_BOLD, px)
        tw = sum(int(f9.getlength(p)) for p, _ in parts)
        if tw <= W - 52 - 8:
            break
    x = W - 8 - tw
    for part, col in parts:
        text(img, (x, fy + 8), part, f9, col)
        x += int(f9.getlength(part))
    return img

def row_sprite(lang, r, on):
    """One row slot (W x 31), placed at y = slot top: fill/highlight, icon, label, chevron."""
    T = TXT[lang]
    big = Image.new("RGBA", (W * SS, ROW_SPR_H * SS), (0, 0, 0, 0))
    d = Comp(big)
    y = 0
    x0, x1 = 6, W - 6
    shape = [(x0, y), (x1, y), (x1, y + RH - 7), (x1 - 7, y + RH), (x0, y + RH)]
    if on:
        grad = Image.new("RGBA", (s(x1 - x0), s(RH)), (0, 0, 0, 0))
        gd = ImageDraw.Draw(grad)
        for i in range(grad.width):
            t = i / grad.width
            c = tuple(int(RED_DK[j] * (1 - t) * 0.95 + 18 * t) for j in range(3))
            gd.line([(i, 0), (i, grad.height)], fill=c + (235,))
        mask = Image.new("L", big.size, 0)
        ImageDraw.Draw(mask).polygon([(s(px), s(py)) for px, py in shape], fill=255)
        layer = Image.new("RGBA", big.size, (0, 0, 0, 0))
        layer.paste(grad, (s(x0), s(y)))
        big = Image.composite(layer, big, mask)
        d = Comp(big)
        line(d, shape + [shape[0]], 1.2, RED + (255,))
        d.rectangle([s(x0), s(y), s(x0 + 2), s(y + RH)], fill=RED + (255,))
    else:
        poly(d, shape, fill=(22, 23, 27, 230))
        line(d, shape + [shape[0]], 0.8, (52, 55, 62, 255))
    ICONS[r](d, 15, y + 8, (WHITE if on else GREY) + (255,))
    img = big.resize((W, ROW_SPR_H), Image.LANCZOS)
    text(img, (36, 20), T["rows"][r], font(F_BOLD, 11), WHITE if on else (214, 216, 222))
    cd = ImageDraw.Draw(img)
    cx, cy = W - 16, 15
    cd.line([(cx, cy - 4), (cx + 4, cy), (cx, cy + 4)], fill=(WHITE if on else GREY) + (255,), width=2)
    return img

def window_start(sel, n):
    return 3 if n <= 3 else max(0, min(sel - 1, n - 3))

def values_of(lang, vals):
    T = TXT[lang]
    return [T[k][v] for k, v in zip(VALUE_KEYS, vals)]

def render(variant, lang, sel, vals, n=NROWS, ids=None, notice=0):
    """Reference composition (what mibflow_menu.c builds): base + 3 row sprites + values.
    ids: global row ids of the list (default 0..n-1); sel/ws are list positions."""
    ids = list(ids) if ids is not None else list(range(n))
    n = len(ids)
    ws = window_start(sel, n)
    img = render_base(variant, lang, ws if n > 3 else 3, n).copy()
    first = 0 if n <= 3 else ws
    allnames = values_of(lang, vals) if vals is not None else [None] * NROWS
    for slot in range(3):
        pos = first + slot
        if pos >= n: continue
        r = ids[pos]
        names = allnames
        on = pos == sel
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        layer.paste(row_sprite(lang, r, on), (0, ROWS_Y[slot]))
        img.alpha_composite(layer)
        if names[r] is not None:
            layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            layer.paste(value_sprite(lang, names[r], on), (W - 22 - SPR_W, ROWS_Y[slot]))
            img.alpha_composite(layer)
    if notice:
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        layer.paste(note_sprite(lang), (0, NOTE_Y))
        img.alpha_composite(layer)
    return img

def check_fit():
    """Label and value must never overlap inside a row (both languages, all values)."""
    fl = font(F_BOLD, 11)
    for lang, T in TXT.items():
        for r in range(NROWS):
            lw = 36 + fl.getlength(T["rows"][r])
            for v in T[VALUE_KEYS[r]]:
                vx = W - 22 - fl.getlength(v)
                assert lw + 6 <= vx, (lang, T["rows"][r], v, lw, vx)
        l1, l2 = T["note"]
        assert 13 + font(F_BOLD, 8).getlength(l1) <= W - 8 and 13 + font(F_BOLD, 7).getlength(l2) <= W - 8, (lang, "note")

# 1.0.2-beta14: notice over the footer while an Android Auto reconnect is pending (zoom changed)
NOTE_Y, NOTE_H = 128, 25

def note_sprite(lang):
    l1, l2 = TXT[lang]["note"]
    big = Image.new("RGBA", (W * SS, NOTE_H * SS), (0, 0, 0, 0))
    d = Comp(big)
    d.rectangle([s(6), s(0), s(W - 6), s(NOTE_H - 1)], fill=(14, 15, 19, 250))
    line(d, [(6, 0.5), (W - 6, 0.5)], 0.8, RED + (255,))
    d.rectangle([s(6), s(0), s(8), s(NOTE_H - 1)], fill=RED + (255,))
    img = big.resize((W, NOTE_H), Image.LANCZOS)
    text(img, (13, 11), l1, font(F_BOLD, 8), WHITE)
    text(img, (13, 21), l2, font(F_BOLD, 7), GREY)
    return img

def value_sprite(lang, txt, on):
    img = Image.new("RGBA", (SPR_W, SPR_H), (0, 0, 0, 0))
    text(img, (SPR_W, 20), txt, font(F_BOLD, 11), RED if on else (214, 216, 222), anchor="rs")
    return img

def to_c(name, png_bytes):
    body = ",".join(str(b) for b in png_bytes)
    return "static const unsigned char %s[%d]={%s};\n" % (name, len(png_bytes), body)

def emit_header(path):
    import io
    check_fit()
    out = ["/* Generated by qmenu_bake.py (MIBFlow Quick Menu v5 red, 2.7.2: up to 8 rows by id, scrolling). Do not edit. */",
           "#ifndef MIBFLOW_MENU_ASSETS_H", "#define MIBFLOW_MENU_ASSETS_H",
           "#define MFQ_W %d" % W, "#define MFQ_H %d" % H, "#define MFQ_SPR_W %d" % SPR_W, "#define MFQ_SPR_H %d" % SPR_H,
           "#define MFQ_ROW_SPR_H %d" % ROW_SPR_H, "#define MFQ_NROWS %d" % NROWS, "#define MFQ_NVALS %d" % NVALS,
           "#define MFQ_NBASES %d" % NBASES, "#define MFQ_NOTE_Y %d" % NOTE_Y, "#define MFQ_NOTE_H %d" % NOTE_H,
           "#define MFQ_VALUE_RIGHT %d" % (W - 22), "static const int MFQ_ROW_Y[3]={%s};" % ",".join(map(str, ROWS_Y)),
           "static const int MFQ_VALUE_BASE[%d]={%s};" % (NROWS, ",".join(map(str, VALUE_BASE)))]
    def png(img, name, lst):
        b = io.BytesIO(); img.save(b, "PNG", optimize=True); out.append(to_c(name, b.getvalue())); lst.append(name)
    bases, rows, sprites = [], [], []
    for vi, v in enumerate(("framed", "floating")):        # index = (variant*2 + lang)*NBASES + k
        for li, lang in enumerate(("pl", "en")):
            for k, (n, ws) in enumerate(BASE_LIST):
                png(render_base(v, lang, ws, n), "MFQ_BASE_%d_%d_%d" % (vi, li, k), bases)
    for li, lang in enumerate(("pl", "en")):               # index = (lang*NROWS + row)*2 + on
        for r in range(NROWS):
            for on in (0, 1):
                png(row_sprite(lang, r, on), "MFQ_ROW_%d_%d_%d" % (li, r, on), rows)
    for li, lang in enumerate(("pl", "en")):               # index = (lang*NVALS + vid)*2 + on
        T = TXT[lang]
        vals = sum((T[k] for k in VALUE_KEYS), [])
        assert len(vals) == NVALS
        for vid, txt in enumerate(vals):
            for on in (0, 1):
                png(value_sprite(lang, txt, on), "MFQ_VAL_%d_%d_%d" % (li, vid, on), sprites)
    notes = []
    for li, lang in enumerate(("pl", "en")):               # 1.0.2-beta14: index = lang
        png(note_sprite(lang), "MFQ_NOTE_%d" % li, notes)
    for nm, lst in (("BASES", bases), ("ROWS", rows), ("VALS", sprites), ("NOTES", notes)):
        out.append("static const unsigned char *const MFQ_%s[%d]={%s};" % (nm, len(lst), ",".join(lst)))
        out.append("static const unsigned int MFQ_%s_LEN[%d]={%s};" % (nm, len(lst), ",".join("sizeof(%s)" % n for n in lst)))
    out.append("#endif")
    open(path, "w").write("\n".join(out) + "\n")

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    os.makedirs(out, exist_ok=True)
    check_fit()
    for v in ("framed", "floating"):
        for sel in range(7):
            render(v, "pl", sel, [0, 0, 1, 1, 1, 0, 1, 1, 2, 1], ids=[0, 1, 2, 3, 4, 5, 8]).save(os.path.join(out, "qm_%s_pl_cp_row%d.png" % (v, sel)))
        for sel in range(5):
            render(v, "pl", sel, [0, 0, 1, 1, 1, 1, 3, 0, 1, 0], ids=[0, 1, 5, 6, 7], notice=sel == 3).save(os.path.join(out, "qm_%s_pl_aa_row%d.png" % (v, sel)))
        render(v, "en", 3, [1, 1, 0, 2, 0, 2, 2, 1, 1, 0], ids=[0, 1, 5, 6, 7]).save(os.path.join(out, "qm_%s_en_aa_row3.png" % v))
    if len(sys.argv) > 2:
        emit_header(sys.argv[2])
    print("ok")
