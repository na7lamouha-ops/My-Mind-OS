#!/usr/bin/env python3
"""ECOM MANITA · part 1 «الإيكوم = 3 مراحل» — motion track 16:9 (1920x1080, 30 fps, silent).

The owner talks freely over it: every stage builds in ~2.5-4 s then HOLDS so he can speak;
the final assembled view holds at the end. Retime to his voice by editing the BEATS below.

run from the repo root:
  python3 edprod/projects/2026-12-08-ecom-manita-transferts/part1.py            # full -> out/part1.mp4 + sheet
  T0=0 T1=10 NAME=part1-test python3 .../part1.py                              # a range only
env: T0/T1 seconds · NAME output stem · SHEET step for the contact sheet (default 1.0)
     STILLS="5,12.3" full-res PNGs at those times · SHEET_ONLY=1 skip the video · WORKERS (default 4)
"""
import math
import os
import subprocess
import sys
import time
from multiprocessing import Pool

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as nd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "edprod", "tools", "lib"))
from edprod_kit import over, scaled, Encoder, clamp01, ease_out, ease_io, font, arrow_rgba  # noqa: E402

OUT = os.path.join(HERE, "out")
KIT = os.path.join(ROOT, "edprod", "assets", "course-kit")
W, H, FPS, CRF = 1920, 1080, 30, 14

# =========================================================== BEATS (retime to the voice here) ==
T_TITLE = 0.0      # «الإيكوم = 3 مراحل» full screen
S1 = 3.5           # stage 1 «ما قبل البيع»   build ~2.6 s, then hold
S2 = 13.5          # stage 2 «الهدف والخطة»   build ~4.0 s (cards pass the gate + Target), then hold
S3 = 24.0          # stage 3 «البيع»           build ~2.6 s, then hold
FIN = 34.0         # assembled view            build ~2.5 s, hold 6 s
END = 42.5
OUT_FADE = 0.3     # every scene finishes fading out before the next text arrives

# =========================================================== look ==
SAFE = (130, 185, 1790, 880)
CYAN = (40, 215, 255)
ORANGE = (255, 120, 20)
GREEN = (43, 217, 107)
WARM = (246, 242, 234)
GREY = (176, 182, 190)
FILL = (7, 13, 21)
RISE = 12          # px, text reveal
TXT_DUR = 0.3      # s, text reveal
STAGGER = 0.12     # s between words


def to_f(im):
    return np.asarray(im).astype(np.float32) / 255


def archivo(size, weight="Bold"):
    f = ImageFont.truetype(os.path.join(KIT, "fonts", "Archivo-VF.ttf"), size)
    f.set_variation_by_name(weight)
    return f


def ease3(x):
    x = clamp01(x)
    return 1 - (1 - x) ** 3


def fade_out(t, end):
    """1 until end-OUT_FADE-0.05, 0 at end-0.05 (gone before the next scene starts)."""
    return 1 - ease_io((t - (end - OUT_FADE - 0.05)) / OUT_FADE)


def add(f, rgb, x, y, k):
    """additive light (already padded rgb)."""
    if k <= 0:
        return
    h, w = rgb.shape[:2]
    x, y = int(round(x)), int(round(y))
    x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    if x1 > x0 and y1 > y0:
        f[y0:y1, x0:x1] += rgb[y0 - y:y1 - y, x0 - x:x1 - x] * k


GPAD = 44


def glow_of(alpha, col, sigma=10, pad=GPAD):
    """padded soft glow of an alpha mask — the pad keeps the blur from ever showing a box edge."""
    g = nd.gaussian_filter(np.pad(alpha, pad), sigma)
    g = g / max(g.max(), 1e-6)
    return g[..., None] * np.array(col, np.float32) / 255


# ----------------------------------------------------------------------- text --
def word_img(s, fnt, col):
    """one word, full line height kept (shared baseline), cropped in x. returns (rgba, baseline)."""
    asc, desc = fnt.getmetrics()
    pad = 8
    rtl = any("؀" <= ch <= "ۿ" for ch in s)
    wd = int(fnt.getlength(s, direction="rtl" if rtl else None)) + 2 * pad + 20
    im = Image.new("RGBA", (wd, asc + desc + 2 * pad), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((pad, pad + asc), s, font=fnt, fill=tuple(col) + (255,), anchor="ls",
                            direction="rtl" if rtl else None)
    a = np.asarray(im)[..., 3]
    cols = np.where(a.max(0) > 0)[0]
    im = im.crop((max(0, cols[0] - 2), 0, min(wd, cols[-1] + 3), im.height))
    return to_f(im), pad + asc


def icon_token(img, size, lift=0.30):
    """non-text token (drawn arrow) sitting on the x-height of a line of `size` px."""
    return img, int(lift * size + img.shape[0] / 2)


def line(tokens, x, base, align="right", gap=None, size=60):
    """lay tokens out right-to-left. tokens = [(rgba, baseline)], first token = rightmost.
    returns [(rgba, x, y_top)]."""
    gap = int(0.30 * size) if gap is None else gap
    total = sum(t[0].shape[1] for t in tokens) + gap * (len(tokens) - 1)
    right = x if align == "right" else x + total / 2
    out = []
    for img, bl in tokens:
        out.append((img, right - img.shape[1], base - bl))
        right -= img.shape[1] + gap
    return out


def words(s, fnt, col):
    return [word_img(w, fnt, col) for w in s.split()]


def draw_line(f, placed, t, t0, alpha=1.0, stagger=STAGGER):
    """word-by-word reveal: fade + 12 px rise in 0.3 s, ease-out."""
    for i, (img, x, y) in enumerate(placed):
        a = ease3((t - t0 - i * stagger) / TXT_DUR)
        if a > 0:
            over(f, img, x, y + RISE * (1 - a), a * alpha)


# ----------------------------------------------------------------------- shapes --
SS = 3


def canvas(w, h):
    im = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im)


def down(im, w, h):
    return to_f(im.resize((w, h), Image.LANCZOS))


def rrect(w, h, r=18, fill=FILL, fill_a=0.88, border=CYAN, bw=2, border_a=1.0):
    im, d = canvas(w, h)
    if fill is not None:
        d.rounded_rectangle([0, 0, w * SS - 1, h * SS - 1], r * SS, fill=tuple(fill) + (int(255 * fill_a),))
    b = None
    if border is not None:
        bim, bd = canvas(w, h)
        bd.rounded_rectangle([bw * SS / 2, bw * SS / 2, w * SS - 1 - bw * SS / 2, h * SS - 1 - bw * SS / 2], r * SS,
                             outline=tuple(border) + (int(255 * border_a),), width=bw * SS)
        im.alpha_composite(bim)
        b = down(bim, w, h)
    return down(im, w, h), b


class Card:
    """rounded card + thin border + padded glow (cyan or orange)."""

    def __init__(self, w, h, r=18, col=CYAN, fill_a=0.88, glow_k=0.33):
        self.w, self.h = w, h
        self.img, border = rrect(w, h, r, fill_a=fill_a, border=col)
        self.glow = glow_of(border[..., 3], col, sigma=9)
        self.glow_k = glow_k

    def draw(self, f, x, y, a=1.0):
        add(f, self.glow, x - GPAD, y - GPAD, self.glow_k * a)
        over(f, self.img, x, y, a)


def border_only(w, h, r, col, bw=2):
    _, b = rrect(w, h, r, fill=None, border=col, bw=bw)
    return b


# clothing silhouettes in a 100 x 130 box (no faces, no bodies — garments only)
SILS = {
    "tshirt": [(30, 12), (42, 8), (50, 14), (58, 8), (70, 12), (92, 32), (80, 44), (72, 37), (72, 122), (28, 122), (28, 37),
               (20, 44), (8, 32)],
    "dress": [(40, 8), (46, 13), (54, 13), (60, 8), (64, 32), (58, 52), (82, 124), (18, 124), (42, 52), (36, 32)],
    "coat": [(36, 6), (50, 20), (64, 6), (84, 20), (92, 84), (81, 86), (78, 48), (78, 126), (22, 126), (22, 48), (19, 86),
             (8, 84), (16, 20)],
    "abaya": [(40, 6), (60, 6), (70, 14), (94, 62), (85, 68), (72, 42), (80, 126), (20, 126), (28, 42), (15, 68), (6, 62),
              (30, 14)],
    "pants": [(26, 8), (74, 8), (82, 126), (58, 126), (50, 44), (42, 126), (18, 126)],
    "hoodie": [(36, 12), (41, 2), (59, 2), (64, 12), (86, 26), (92, 80), (80, 82), (76, 46), (76, 120), (24, 120), (24, 46),
               (20, 82), (8, 80), (14, 26)],
    "skirt": [(32, 22), (68, 22), (68, 32), (88, 124), (12, 124), (32, 32)],
    "jacket": [(34, 10), (50, 22), (66, 10), (86, 24), (92, 96), (79, 96), (76, 54), (76, 108), (24, 108), (24, 54), (21, 96),
               (8, 96), (14, 24)],
}
SIL_DETAIL = {  # darker seams so the garment reads
    "coat": [[(50, 20), (50, 126)], [(36, 6), (44, 40), (50, 20)], [(64, 6), (56, 40), (50, 20)]],
    "hoodie": [[(36, 86), (64, 86)], [(42, 12), (50, 26), (58, 12)]],
    "jacket": [[(50, 22), (50, 108)]],
    "skirt": [[(32, 32), (68, 32)]],
    "pants": [[(26, 18), (74, 18)]],
}
SIL_ORDER = ["dress", "coat", "tshirt", "abaya", "hoodie", "pants", "jacket", "skirt"]
CW, CH = 120, 156


def model_card_img(kind, trend):
    """feed card: rounded, cyan border, garment silhouette, two placeholder lines (no numbers, no names)."""
    im, d = canvas(CW, CH)
    d.rounded_rectangle([0, 0, CW * SS - 1, CH * SS - 1], 14 * SS, fill=FILL + (235,))
    ox, oy, k = 22, 14, 0.76                      # silhouette box 76 x 99
    pts = [((ox + x * k) * SS, (oy + y * k) * SS) for x, y in SILS[kind]]
    d.polygon(pts, fill=WARM + (238,))
    for seg in SIL_DETAIL.get(kind, []):
        d.line([((ox + x * k) * SS, (oy + y * k) * SS) for x, y in seg], fill=FILL + (200,), width=2 * SS)
    d.rounded_rectangle([16 * SS, 124 * SS, 86 * SS, 130 * SS], 3 * SS, fill=GREY + (150,))
    d.rounded_rectangle([16 * SS, 137 * SS, 58 * SS, 142 * SS], 3 * SS, fill=GREY + (90,))
    if trend:
        d.ellipse([(CW - 22) * SS, 12 * SS, (CW - 12) * SS, 22 * SS], fill=ORANGE + (255,))
    bw = 2
    d.rounded_rectangle([SS, SS, CW * SS - 1 - SS, CH * SS - 1 - SS], 14 * SS, outline=CYAN + (240,), width=bw * SS)
    return down(im, CW, CH)


CARD_BORDER_C = border_only(CW, CH, 14, CYAN)
CARD_BORDER_O = border_only(CW, CH, 14, ORANGE, bw=3)
CARD_GLOW_C = glow_of(CARD_BORDER_C[..., 3], CYAN, sigma=8)
CARD_GLOW_O = glow_of(CARD_BORDER_O[..., 3], ORANGE, sigma=9)

N_CARDS = 12
CARDS = [model_card_img(SIL_ORDER[i % 8], trend=(i % 3 == 0)) for i in range(N_CARDS)]


def check_badge(r=17):
    s = 2 * r + 2
    im, d = canvas(s, s)
    d.ellipse([SS, SS, (s - 1) * SS, (s - 1) * SS], fill=GREEN + (255,))
    d.line([(0.30 * s * SS, 0.52 * s * SS), (0.45 * s * SS, 0.67 * s * SS), (0.72 * s * SS, 0.36 * s * SS)],
           fill=(255, 255, 255, 255), width=int(0.11 * s * SS), joint="curve")
    return down(im, s, s)


CHECK = check_badge()


def draw_model(f, i, x, y, a=1.0, orange=0.0, scale=1.0, check=0.0):
    if a <= 0:
        return
    img = CARDS[i] if scale == 1.0 else scaled(CARDS[i], scale)
    gw = CARD_GLOW_C if scale == 1.0 else None
    if gw is not None:
        add(f, gw, x - GPAD, y - GPAD, 0.22 * a * (1 - orange))
        add(f, CARD_GLOW_O, x - GPAD, y - GPAD, 0.42 * a * orange)
    over(f, img, x, y, a)
    if orange > 0 and scale == 1.0:
        over(f, CARD_BORDER_O, x, y, a * orange)
    if check > 0:
        over(f, CHECK, x - 12, y - 12, a * check)


# ----------------------------------------------------------------------- icons --
def stroke_icon(w, h, draw_fn):
    im, d = canvas(w, h)
    draw_fn(d, SS)
    return down(im, w, h)


def globe_img(r=165):
    s = 2 * r + 8
    c = s / 2

    def fn(d, k):
        C = lambda *v: [x * k for x in v]  # noqa: E731
        d.ellipse(C(c - r, c - r, c + r, c + r), fill=(8, 22, 34, 150), outline=CYAN + (235,), width=2 * k)
        for lat in (-60, -30, 0, 30, 60):
            yy = c + r * math.sin(math.radians(lat))
            hw = r * math.cos(math.radians(lat))
            eh = hw * 0.16
            d.arc(C(c - hw, yy - eh, c + hw, yy + eh), 0, 180, fill=CYAN + (120,), width=k)
        for lon in (0, 30, 60):
            hw = r * math.sin(math.radians(lon)) if lon else 0.5
            d.ellipse(C(c - hw, c - r, c + hw, c + r), outline=CYAN + (110,), width=k)
    return stroke_icon(int(s), int(s), fn)


GLOBE_R = 165
GLOBE = globe_img(GLOBE_R)
GLOBE_GLOW = glow_of(GLOBE[..., 3] * (GLOBE[..., 1] > 0.5), CYAN, sigma=14)
GX0, GY0 = 960, 605                               # globe centre in stage 1
MARKETS = [(-0.45, -0.38), (0.18, -0.52), (0.52, -0.08), (-0.12, 0.10), (0.30, 0.42), (-0.55, 0.30)]


def draw_globe(f, t, cx, cy, a, k=1.0):
    if a <= 0:
        return
    g = GLOBE if k == 1.0 else scaled(GLOBE, k)
    r = GLOBE_R * k
    gh = g.shape[0]
    add(f, GLOBE_GLOW if k == 1.0 else scaled(np.dstack([GLOBE_GLOW, np.ones(GLOBE_GLOW.shape[:2])]), k)[..., :3],
        cx - gh / 2 - (GPAD if k == 1.0 else GPAD * k), cy - gh / 2 - (GPAD if k == 1.0 else GPAD * k), 0.25 * a)
    over(f, g, cx - gh / 2, cy - gh / 2, a)
    # radar sweep (soft trailing wedge, clipped to the disc — no rectangle can show)
    R = int(r)
    yy, xx = np.mgrid[-R:R, -R:R].astype(np.float32)
    rr = np.sqrt(xx ** 2 + yy ** 2)
    ang = np.arctan2(yy, xx)
    sw = t * 1.6
    d = np.mod(sw - ang, 2 * np.pi)                # behind the beam
    wedge = np.exp(-d / 0.55) * np.clip((r - rr) / 6, 0, 1) * np.clip(rr / 20, 0, 1)
    x0, y0 = int(cx) - R, int(cy) - R
    f[y0:y0 + 2 * R, x0:x0 + 2 * R] += wedge[..., None] * np.array(CYAN, np.float32) / 255 * 0.33 * a
    # market dots light up when the sweep passes
    for mx, my in MARKETS:
        px, py = cx + mx * r, cy + my * r
        da = (sw - math.atan2(my, mx)) % (2 * math.pi)
        p = 0.35 + 0.65 * math.exp(-da / 0.9)
        dot(f, px, py, 5 * k, ORANGE, a * p)


def dot(f, x, y, rad, col, a):
    """soft-edged disc + small halo, computed on a padded patch."""
    R = int(rad * 5) + 2
    yy, xx = np.mgrid[-R:R, -R:R].astype(np.float32)
    rr = np.sqrt((xx - (x - int(x))) ** 2 + (yy - (y - int(y))) ** 2)
    core = np.clip(rad - rr + 0.5, 0, 1)
    halo = np.exp(-(rr / (rad * 2.2)) ** 2) * 0.6
    x0, y0 = int(x) - R, int(y) - R
    c = np.array(col, np.float32) / 255
    sl = f[y0:y0 + 2 * R, x0:x0 + 2 * R]
    sl[:] = sl * (1 - core[..., None] * a) + c * core[..., None] * a + c * halo[..., None] * a * 0.7


def sewing_icon():
    def fn(d, k):
        L = lambda pts: [(x * k, y * k) for x, y in pts]  # noqa: E731
        w = 5 * k
        d.rounded_rectangle([8 * k, 92 * k, 152 * k, 106 * k], 5 * k, outline=WARM + (255,), width=w)
        d.line(L([(118, 92), (118, 30)]), fill=WARM + (255,), width=w)
        d.line(L([(140, 92), (140, 30)]), fill=WARM + (255,), width=w)
        d.rounded_rectangle([26 * k, 18 * k, 146 * k, 42 * k], 10 * k, outline=WARM + (255,), width=w)
        d.line(L([(32, 42), (32, 60), (52, 60), (52, 42)]), fill=WARM + (255,), width=w, joint="curve")
        d.ellipse([136 * k, 46 * k, 160 * k, 70 * k], outline=CYAN + (255,), width=w)
        d.rounded_rectangle([76 * k, 2 * k, 92 * k, 18 * k], 3 * k, outline=ORANGE + (255,), width=4 * k)
    return stroke_icon(166, 112, fn)


def needle_img():
    def fn(d, k):
        d.line([(4 * k, 0), (4 * k, 20 * k)], fill=CYAN + (255,), width=3 * k)
    return stroke_icon(9, 22, fn)


def arrow_line(length, col, left=True, w=6, head=16):
    def fn(d, k):
        y = head
        if left:
            d.line([(head * k, y * k), (length * k, y * k)], fill=col + (255,), width=w * k)
            d.polygon([(0, y * k), (head * 1.3 * k, (y - head) * k), (head * 1.3 * k, (y + head) * k)], fill=col + (255,))
        else:
            d.line([(0, y * k), ((length - head) * k, y * k)], fill=col + (255,), width=w * k)
            d.polygon([(length * k, y * k), ((length - head * 1.3) * k, (y - head) * k),
                       ((length - head * 1.3) * k, (y + head) * k)], fill=col + (255,))
    return stroke_icon(length + 2, 2 * head + 2, fn)


def parcel_icon(w=56, h=50, col=ORANGE):
    def fn(d, k):
        top = 12
        d.polygon([(2 * k, top * k), (14 * k, 2 * k), ((w - 2) * k, 2 * k), ((w - 14) * k, top * k)],
                  fill=(60, 34, 14, 255), outline=col + (255,))
        d.rectangle([2 * k, top * k, (w - 14) * k, (h - 2) * k], fill=(38, 24, 12, 255), outline=col + (255,), width=3 * k)
        d.polygon([((w - 14) * k, top * k), ((w - 2) * k, 2 * k), ((w - 2) * k, (h - 14) * k), ((w - 14) * k, (h - 2) * k)],
                  fill=(26, 16, 8, 255), outline=col + (255,))
        d.line([(((w - 12) / 2 - 2) * k, top * k), (((w - 12) / 2 - 2) * k, (h - 2) * k)], fill=WARM + (200,), width=3 * k)
    return stroke_icon(w, h, fn)


def flag_icon():
    def fn(d, k):
        d.line([(4 * k, 2 * k), (4 * k, 62 * k)], fill=WARM + (255,), width=4 * k)
        d.polygon([(6 * k, 4 * k), (40 * k, 14 * k), (6 * k, 26 * k)], fill=CYAN + (255,))
    return stroke_icon(44, 64, fn)


SEWING, NEEDLE = sewing_icon(), needle_img()
ARR_L = arrow_line(110, ORANGE, left=True)
ARR_R = arrow_line(110, CYAN, left=False)
PARCEL = parcel_icon()
FLAG = flag_icon()
BEAM_ARROW = arrow_rgba(40, 26, CYAN)


def beam_img(length, col=CYAN):
    """horizontal beam: thin core + padded glow. returns (core rgba, glow rgb)."""
    a = np.zeros((6, length), np.float32)
    a[2:4] = 1
    a[1] = a[4] = 0.4
    core = np.concatenate([np.ones((6, length, 3), np.float32) * (np.array(col, np.float32) / 255 * 0.6 + 0.4),
                           a[..., None]], -1)
    return core, glow_of(a, col, sigma=7)


def partial_glow(gl, L, n):
    """glow of the last n px of a length-L padded strip, with a soft left end (no hard cut)."""
    g = gl[:, L - n:].copy()
    ramp = np.clip(np.arange(g.shape[1], dtype=np.float32) / (2 * GPAD), 0, 1) ** 1.5
    return g * ramp[None, :, None]


def draw_beam(f, b, x_right, y, reveal, a):
    """draw beam b ending at x_right, revealed from the right to the left."""
    core, gl = b
    L = core.shape[1]
    n = int(L * clamp01(reveal))
    if n <= 0 or a <= 0:
        return
    over(f, core[:, L - n:], x_right - n, y - 3, a)
    g = gl if n == L else partial_glow(gl, L, n)
    add(f, g, x_right - n - GPAD, y - 3 - GPAD, 0.55 * a)


# ----------------------------------------------------------------------- texts --
F_TITLE_BIG = font("ExtraBold", 120)
F_TITLE = font("ExtraBold", 72)
F_SUB = font("Medium", 40)
F_CAP = font("Medium", 34)
F_NODE = font("Bold", 36)
F_FCARD = font("ExtraBold", 48)
F_FSUB = font("Medium", 27)
N_BIG = archivo(120, "ExtraBold")
N_HEAD = archivo(76, "ExtraBold")
N_BADGE = archivo(46, "Bold")
N_FBADGE = archivo(34, "Bold")
F_TARGET = archivo(46, "Bold")


def title_tokens(fa, fn, col=WARM):
    return [word_img("الإيكوم", fa, col), word_img("=", fn, CYAN), word_img("3", fn, ORANGE), word_img("مراحل", fa, col)]


def sub3_tokens(fnt, size, col):
    arr = scaled(arrow_rgba(46, 30, CYAN), size / 46)
    return [word_img("فاليدي", fnt, col), icon_token(arr, size), word_img("الورشة", fnt, col), icon_token(arr, size),
            word_img("نبيعو", fnt, col)]


# title screen
TITLE_BIG = line(title_tokens(F_TITLE_BIG, N_BIG), 960, 585, align="center", size=120)
UNDERLINE = beam_img(520)

# stage headers: badge on the right, title + sub right-aligned next to it
BADGE = Card(84, 84, r=18, col=CYAN, glow_k=0.3)
HEAD_RIGHT = 1780 - 84 - 30
STAGES = [
    ("1", "ما قبل البيع", words("منتج يحلّ مشكل ولا ترند", F_SUB, GREY)),
    ("2", "الهدف والخطة", words("شكون يوافق الخطة؟", F_SUB, GREY)),
    ("3", "البيع", sub3_tokens(F_SUB, 40, GREY)),
]
HEADS = []
for num, ttl, sub in STAGES:
    HEADS.append((word_img(num, N_BADGE, CYAN),
                  line(words(ttl, F_TITLE, WARM), HEAD_RIGHT, 268, size=72),
                  line(sub, HEAD_RIGHT, 334, size=40)))


def draw_head(f, t, k, t0, alpha):
    num, ttl, sub = HEADS[k]
    a = ease3((t - t0) / TXT_DUR)
    bx, by = 1780 - 84, 204
    if a > 0:
        BADGE.draw(f, bx, by + RISE * (1 - a), a * alpha)
        img = num[0]
        over(f, img, bx + 42 - img.shape[1] / 2, by + 42 + RISE * (1 - a) - (num[1] - 17), a * alpha)
    draw_line(f, ttl, t, t0 + 0.12, alpha)
    draw_line(f, sub, t, t0 + 0.12 + STAGGER * len(ttl) + 0.15, alpha)


CAPTION = line(words("المصمّمين في العالم يلقاو الجديد", F_CAP, GREY), 960, 852, align="center", size=34)

# ----------------------------------------------------------------------- stage 1 layout --
FEED_R = [(x, y) for y in (440, 620) for x in (1550, 1400, 1250)]   # right group (cards 0..5)
FEED_L = [(x, y) for y in (440, 620) for x in (250, 400, 550)]      # left group  (cards 6..11)
FEED = FEED_R + FEED_L
ARRIVE = [0, 6, 1, 7, 2, 8, 3, 9, 4, 10, 5, 11]                      # alternate sides
SLIDE = 120


def feed_pos(i, t):
    k = ARRIVE.index(i)
    t0 = S1 + 0.55 + k * 0.12
    p = ease3((t - t0) / 0.55)
    x, y = FEED[i]
    side = 1 if i < 6 else -1
    return x + side * SLIDE * (1 - p), y, p


# ----------------------------------------------------------------------- stage 2 layout --
QUEUE = [3, 7, 0, 10, 5, 1, 8, 11, 2, 6, 4, 9]       # queue slot of card i (0 = front, at the gate side)
KEEP_SLOTS = (2, 6, 9)                                # the 3rd, 7th and 10th to reach the gate stay
ROW_Y = 418
Q_X0, Q_DX = 1110, 48
GATE_X = 1010                                         # card centre x at the gate
GATE = Card(170, 232, r=22, col=CYAN, fill_a=0.0, glow_k=0.5)
GATE_LABEL = line(words("الخطة", font("Bold", 34), CYAN), GATE_X, 372, align="center", size=34)
KEPT_X = [230, 400, 570]
MARCH0, MARCH_DT, T_GATE, T_AFTER = 0.95, 0.17, 0.34, 0.5
BAR_X0, BAR_X1, BAR_Y, BAR_H = 260, 1660, 774, 16
BAR_FILL = 0.62
TARGET_TXT = word_img("Target", F_TARGET, ORANGE)
T_TARGET = 3.3                                        # (relative to S2)


def card_of_slot(q):
    return QUEUE.index(q)


def stage2_card(i, t):
    """returns (x, y, alpha, orange, check, scale) for card i at time t (t >= S2)."""
    q = QUEUE[i]
    fx, fy = FEED[i]
    qx = Q_X0 + q * Q_DX
    u = t - S2
    p = ease_io(u / 0.8)
    x, y = fx + (qx - fx) * p, fy + (ROW_Y - fy) * p
    t0 = MARCH0 + q * MARCH_DT
    if u < t0:
        return x, y, 1.0, 0.0, 0.0
    gx = GATE_X - CW / 2
    p = ease_io((u - t0) / T_GATE)
    x = qx + (gx - qx) * p
    if p < 1:
        return x, ROW_Y, 1.0, 0.0, 0.0
    v = u - t0 - T_GATE
    if q in KEEP_SLOTS:
        k = KEEP_SLOTS.index(q)
        o = ease3(v / 0.18)
        p = ease3((v - 0.12) / T_AFTER)
        return gx + (KEPT_X[k] - gx) * p, ROW_Y, 1.0, o, ease3((v - 0.3) / 0.3)
    p = ease3(v / 0.28)
    return gx, ROW_Y + 60 * p, (1 - p) ** 1.5, 0.0, 0.0


# ----------------------------------------------------------------------- stage 3 layout --
NODE_X = [1560, 1160, 760, 360]
NODE_Y = 600
NODE_W, NODE_H = 232, 214
NODE = Card(NODE_W, NODE_H, r=18, col=CYAN)
NODE_LABELS = [line(words(s, F_NODE, WARM), x, NODE_Y + NODE_H / 2 - 26, align="center", size=36)
               for s, x in zip(["فاليدي", "الورشة", "نتفاوضو", "البيع"], NODE_X)]
NODE_T = [0.35, 0.85, 1.35, 1.85]                    # node appear times (relative to S3)
BEAM_T = [0.65, 1.15, 1.65]
GAP_BEAM = beam_img(NODE_X[0] - NODE_X[1] - NODE_W - 24)
KEPT_CARDS = [card_of_slot(q) for q in KEEP_SLOTS]
MINI_K = 0.58


def node_icon(f, n, t, cx, cy, a):
    if n == 0:   # the 3 validated models, fanned, with a check
        for j, i in enumerate(KEPT_CARDS):
            img = scaled(CARDS[i], MINI_K)
            over(f, img, cx - img.shape[1] / 2 + (1 - j) * 46, cy - img.shape[0] / 2 + abs(1 - j) * 6, a)
        over(f, CHECK, cx + 46 + 70 * MINI_K / 2 - 4, cy - 156 * MINI_K / 2 - 14, a)
    elif n == 1:  # workshop: sewing machine, needle stitching
        over(f, SEWING, cx - 83, cy - 56, a)
        bob = 4 * (0.5 + 0.5 * math.sin(t * 9))
        over(f, NEEDLE, cx - 83 + 42 - 4, cy - 56 + 58 + bob, a)
    elif n == 2:  # negotiate: two opposite arrows
        s = 6 * math.sin(t * 2.2)
        over(f, ARR_L, cx - 56 - s, cy - 40, a)
        over(f, ARR_R, cx - 56 + s, cy + 6, a)
    else:         # sale: parcels leaving to the left on a loop
        x_start, x_end, period = cx + 44, cx - 100, 2.4   # parcel left edge stays inside the card
        for j in range(3):
            ph = ((t / period) + j / 3) % 1
            x = x_start + (x_end - x_start) * ph
            fa = clamp01(ph / 0.2) * clamp01((1 - ph) / 0.25)
            over(f, PARCEL, x, cy - 22, a * fa)


# ----------------------------------------------------------------------- final layout --
FC_X = [1440, 960, 480]
FC_Y = 590
FC_W, FC_H = 380, 330
FCARD = Card(FC_W, FC_H, r=18, col=CYAN, glow_k=0.38)
FBADGE = Card(60, 60, r=14, col=CYAN, glow_k=0.25)
F_HEAD = line(title_tokens(F_TITLE, N_HEAD), 960, 282, align="center", size=72)
FC_T = [0.4, 1.0, 1.6]
FB_T = [0.75, 1.35]
FIN_BEAM = beam_img(FC_X[0] - FC_X[1] - FC_W - 16)   # one segment per gap, never through a card
FIN_SUBS = [words("منتج يحلّ مشكل ولا ترند", F_FSUB, GREY), words("شكون يوافق الخطة؟", F_FSUB, GREY),
            sub3_tokens(F_FSUB, 27, GREY)]
FIN_TITLES = ["ما قبل البيع", "الهدف والخطة", "البيع"]
FCONT = []
for k in range(3):
    cx = FC_X[k]
    top = FC_Y - FC_H / 2
    FCONT.append((word_img(str(k + 1), N_FBADGE, CYAN),
                  line(words(FIN_TITLES[k], F_FCARD, WARM), cx, top + 236, align="center", size=48),
                  line(FIN_SUBS[k], cx, top + 290, align="center", size=27)))
MINI_BAR_TXT = word_img("Target", archivo(26, "Bold"), ORANGE)


def fin_icon(f, k, t, cx, cy, a):
    if k == 0:
        draw_globe(f, t, cx, cy, a, k=0.40)
    elif k == 1:
        x0, x1 = cx - 120, cx + 120
        img, bl = MINI_BAR_TXT
        over(f, img, x1 - img.shape[1], cy - 40, a)
        trk, _ = rrect(240, 12, 6, fill=(255, 255, 255), fill_a=0.14, border=None)
        over(f, trk, x0, cy + 8, a)
        fl, _ = rrect(int(240 * BAR_FILL), 12, 6, fill=ORANGE, fill_a=1.0, border=None)
        over(f, fl, x1 - fl.shape[1], cy + 8, a)
        over(f, scaled(FLAG, 0.6), x0 - 4, cy - 30, a)
    else:
        over(f, PARCEL, cx - 28 + 36, cy - 25, a)
        over(f, scaled(SEWING, 0.55), cx - 46 - 40, cy - 31, a)


# ----------------------------------------------------------------------- frame --
BG = to_f(Image.open(os.path.join(KIT, "background", "master-eclairs-1920x1080.png")).convert("RGB"))
TRACK, _ = rrect(BAR_X1 - BAR_X0, BAR_H, BAR_H // 2, fill=(255, 255, 255), fill_a=0.13, border=None)
FILL_FULL, _ = rrect(BAR_X1 - BAR_X0, BAR_H, BAR_H // 2, fill=ORANGE, fill_a=1.0, border=None)
FILL_GLOW = glow_of(np.ones((BAR_H, BAR_X1 - BAR_X0), np.float32), ORANGE, sigma=10)


def frame(t):
    f = BG.copy()

    # ---- title screen
    if t < S1:
        a = fade_out(t, S1)
        draw_line(f, TITLE_BIG, t, T_TITLE + 0.3, a, stagger=0.16)
        draw_beam(f, UNDERLINE, 960 + 260, 640, ease_io((t - 1.1) / 0.6), a)

    # ---- stage 1: world scan + designers' feed
    if S1 <= t < S2 + 1.0:
        a = fade_out(t, S2)
        if t < S2:
            draw_head(f, t, 0, S1, a)
            g = ease3((t - S1 - 0.2) / 0.5)
            draw_globe(f, t, GX0, GY0 + RISE * (1 - g), g * a)
            draw_line(f, CAPTION, t, S1 + 2.2, a)
        if t < S2:
            for i in range(N_CARDS):
                x, y, p = feed_pos(i, t)
                draw_model(f, i, x, y, p)

    # ---- stage 2: the plan is the gate, a few models stay, Target
    if S2 <= t < S3:
        a = fade_out(t, S3)
        draw_head(f, t, 1, S2 + 0.05, a)
        u = t - S2
        ga = ease3((u - 0.45) / 0.4) * a
        gx, gy = GATE_X - 85, ROW_Y + CH / 2 - 116
        hit = 0.0      # the gate flashes orange each time a model is kept
        for q in KEEP_SLOTS:
            v = u - (MARCH0 + q * MARCH_DT + T_GATE)
            if v > -0.05:
                hit = max(hit, math.exp(-max(v, 0) / 0.35))
        if ga > 0:
            add(f, GATE.glow, gx - GPAD, gy - GPAD, GATE.glow_k * ga)
            draw_line(f, GATE_LABEL, t, S2 + 0.5, a)
        order = sorted(range(N_CARDS), key=lambda i: -QUEUE[i])
        for i in order:
            x, y, ca, o, c = stage2_card(i, t)
            draw_model(f, i, x, y, ca * a, orange=o, check=c)
        if ga > 0:   # gate frame on top so the cards pass *through* it
            over(f, GATE.img, gx, gy, ga)
            if hit * ga > 0.01:
                add(f, glow_of_gate_orange(), gx - GPAD, gy - GPAD, 0.7 * hit * ga)
        # Target
        tr = ease3((u - T_TARGET) / TXT_DUR)
        ta = tr * a
        if ta > 0:
            img, bl = TARGET_TXT
            over(f, img, BAR_X1 - img.shape[1], BAR_Y - 22 - bl + RISE * (1 - tr), ta)
            rv = ease_io((u - T_TARGET - 0.1) / 0.45)
            n = int((BAR_X1 - BAR_X0) * rv)
            if n > 0:
                over(f, TRACK[:, -n:], BAR_X1 - n, BAR_Y, a)
            fa = ease_io((u - T_TARGET - 0.5) / 0.9) * BAR_FILL
            n = int((BAR_X1 - BAR_X0) * fa)
            if n > 2:
                over(f, FILL_FULL[:, -n:], BAR_X1 - n, BAR_Y, a)
                add(f, partial_glow(FILL_GLOW, BAR_X1 - BAR_X0, n), BAR_X1 - n - GPAD, BAR_Y - GPAD, 0.35 * a)
                # slow light sweep along the filled part during the hold
                ph = ((u - T_TARGET - 1.4) / 2.8) % 1 if u > T_TARGET + 1.4 else -1
                if ph >= 0:
                    sx = BAR_X1 - ph * n
                    dot(f, sx, BAR_Y + BAR_H / 2, 5, (255, 220, 170), a * 0.8 * math.sin(math.pi * ph))
            fl = ease3((u - T_TARGET - 0.35) / TXT_DUR) * a
            if fl > 0:
                over(f, FLAG, BAR_X0 - 6, BAR_Y - 58 + RISE * (1 - fl), fl)

    # ---- stage 3: validated -> workshop -> negotiate -> sale
    if S3 <= t < FIN:
        a = fade_out(t, FIN)
        u = t - S3
        draw_head(f, t, 2, S3 + 0.05, a)
        for k, bt in enumerate(BEAM_T):
            xr = NODE_X[k] - NODE_W / 2 - 12
            draw_beam(f, GAP_BEAM, xr, NODE_Y, ease_io((u - bt) / 0.35), a)
            ba = ease3((u - bt - 0.25) / 0.25) * a
            mid = (NODE_X[k] + NODE_X[k + 1]) / 2
            if ba > 0:
                over(f, BEAM_ARROW, mid - 20, NODE_Y - 13, ba)
        if u > 2.6:   # energy pulse running right -> left through the chain
            ph = ((u - 2.6) / 2.6) % 1
            px = NODE_X[0] - ph * (NODE_X[0] - NODE_X[3])
            inside = any(abs(px - nx) < NODE_W / 2 + 4 for nx in NODE_X)
            if not inside:
                dot(f, px, NODE_Y, 4, (200, 245, 255), a)
        for n in range(4):
            na = ease3((u - NODE_T[n]) / TXT_DUR) * a
            if na <= 0:
                continue
            dy = RISE * (1 - ease3((u - NODE_T[n]) / TXT_DUR))
            NODE.draw(f, NODE_X[n] - NODE_W / 2, NODE_Y - NODE_H / 2 + dy, na)
            node_icon(f, n, t, NODE_X[n], NODE_Y - 28 + dy, na)
            for img, x, y in NODE_LABELS[n]:
                over(f, img, x, y + dy, na)

    # ---- final: the 3 stages, one beam, hold
    if t >= FIN:
        u = t - FIN
        draw_line(f, F_HEAD, t, FIN + 0.05, 1.0, stagger=0.14)
        for k, bt in enumerate(FB_T):
            xr = FC_X[k] - FC_W / 2 - 8
            draw_beam(f, FIN_BEAM, xr, FC_Y, ease_io((u - bt + 0.1) / 0.3), 1.0)
        if u > 2.6:   # energy pulse hopping right -> left through the gaps
            ph = ((u - 2.6) / 3.0) % 1
            px = FC_X[0] - ph * (FC_X[0] - FC_X[2])
            if not any(abs(px - cx) < FC_W / 2 + 6 for cx in FC_X):
                dot(f, px, FC_Y, 5, (200, 245, 255), 1.0)
        for k in range(3):
            ca = ease3((u - FC_T[k]) / TXT_DUR)
            if ca <= 0:
                continue
            dy = RISE * (1 - ca)
            x0, y0 = FC_X[k] - FC_W / 2, FC_Y - FC_H / 2 + dy
            FCARD.draw(f, x0, y0, ca)
            FBADGE.draw(f, x0 + FC_W - 60 - 20, y0 + 20, ca)
            num, ttl, sub = FCONT[k]
            over(f, num[0], x0 + FC_W - 50 - num[0].shape[1] / 2, y0 + 50 - (num[1] - 12), ca)
            fin_icon(f, k, t, FC_X[k], y0 + 110, ca)
            for img, x, y in ttl + sub:
                over(f, img, x, y + dy, ca)
        for k, bt in enumerate(FB_T):
            ba = ease3((u - bt) / 0.3)
            mid = (FC_X[k] + FC_X[k + 1]) / 2
            if ba > 0:
                over(f, BEAM_ARROW, mid - 20, FC_Y - 13, ba)
    return np.clip(f, 0, 1)


_GATE_O = None


def glow_of_gate_orange():
    global _GATE_O
    if _GATE_O is None:
        _, b = rrect(170, 232, 22, fill=None, border=ORANGE, bw=3)
        _GATE_O = glow_of(b[..., 3], ORANGE, sigma=10)
    return _GATE_O


glow_of_gate_orange()


def render_u8(i):
    return (np.clip(frame(i / FPS), 0, 1) * 255 + 0.5).astype(np.uint8)


# ----------------------------------------------------------------------- main --
def main():
    os.makedirs(OUT, exist_ok=True)
    t0, t1 = float(os.environ.get("T0", 0)), float(os.environ.get("T1", END))
    name = os.environ.get("NAME", "part1")
    step = float(os.environ.get("SHEET", 1.0))
    workers = int(os.environ.get("WORKERS", 4))
    clock = time.time()
    idx = list(range(int(round(t0 * FPS)), int(round(t1 * FPS))))
    if not os.environ.get("SHEET_ONLY"):
        path = os.path.join(OUT, f"{name}.mp4")
        p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                              "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", str(CRF),
                              "-profile:v", "high", "-pix_fmt", "yuv420p", "-color_primaries", "bt709",
                              "-color_trc", "bt709", "-colorspace", "bt709", "-color_range", "tv",
                              "-movflags", "+faststart", path], stdin=subprocess.PIPE)
        with Pool(workers) as pool:
            for fr in pool.imap(render_u8, idx, chunksize=6):
                p.stdin.write(fr.tobytes())
        p.stdin.close()
        p.wait()
        print("video", path, f"{time.time() - clock:.1f}s")
    # contact sheet (1 frame / step) + stills
    times = list(np.arange(t0, t1 - 1e-6, step)) + [t1 - 1 / FPS]
    thumbs = []
    with Pool(workers) as pool:
        frames = pool.map(render_u8, [int(round(x * FPS)) for x in times])
    for x, fr in zip(times, frames):
        im = Image.fromarray(fr).resize((384, 216), Image.LANCZOS)
        ImageDraw.Draw(im).text((6, 4), f"{x:.1f}s", fill=(255, 255, 0))
        thumbs.append(im)
    cols = 6
    rows = math.ceil(len(thumbs) / cols)
    sheet = Image.new("RGB", (cols * 388, rows * 220), (20, 20, 20))
    for k, im in enumerate(thumbs):
        sheet.paste(im, ((k % cols) * 388 + 2, (k // cols) * 220 + 2))
    sheet.save(os.path.join(OUT, f"{name}-sheet.png"))
    for s in [x for x in os.environ.get("STILLS", "").split(",") if x]:
        Image.fromarray(render_u8(int(round(float(s) * FPS)))).save(os.path.join(OUT, f"{name}-still-{float(s):05.1f}.png"))
    print("sheet", os.path.join(OUT, f"{name}-sheet.png"), f"{time.time() - clock:.1f}s")


if __name__ == "__main__":
    main()
