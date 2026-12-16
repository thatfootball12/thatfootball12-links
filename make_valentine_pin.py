#!/usr/bin/env python3
"""
Valentine's gift pin (the Christmas gift-tag pin, rebuilt as a Valentine's Day design).

Takes a clean AI photo (holiday-2026/pins/<id>_ai.jpg, or --photo) and writes
valentines-2027/pins/<id>_val.jpg, a 1000x1500 pin: rose-to-burgundy heart-pattern
background, a cream "VALENTINE'S DAY / GIFTS FOR HIM" banner with a scalloped edge
and the ThatFootball12 helmet logo, the photo in a rounded cream frame, floating
hearts, and a crimson ribbon banner with the headline and the product name. No
price or deal wording (safe for Amazon). The source photo is never written to.

Usage:
    py -3 make_valentine_pin.py N197 N183 ...      (the ids in PINS below)
    py -3 make_valentine_pin.py N197 --photo x.jpg (another source photo)
"""

import argparse
import math
import os
import random

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

REPO = os.path.dirname(os.path.abspath(__file__))
SRC_DIR = os.path.join(REPO, "holiday-2026", "pins")
OUT_DIR = os.path.join(REPO, "valentines-2027", "pins")
LOGO = os.path.join(REPO, "assets", "icons", "icon-512.png")
W, H = 1000, 1500
S = 2  # supersampling for the shapes

CRIMSON = (196, 24, 66)
DEEP = (128, 12, 44)
WINE = (84, 8, 30)
ROSE = (240, 120, 150)
BLUSH = (255, 208, 218)
CREAM = (255, 244, 238)
GOLD = (226, 182, 82)

FONT_SERIF = os.path.join(REPO, "assets", "fonts", "Lora-Variable.ttf")
SANS_TTF = ["/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf",
            os.path.join(REPO, "assets", "fonts", "Oswald-Bold.ttf"),
            "C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf"]  # Windows fallback

# id: (headline, product line)
PINS = {
    "N197": ("Scents He'll Love", "Viking Revolution Cologne Set"),
    "N183": ("A Wallet Worth Keeping", "Bull Guard Leather Bifold"),
    "N196": ("A Cozy Night In", "RockDove Sherpa Slippers"),
    "N193": ("Keep Him Warm", "Carhartt Watch Cap"),
    "N66": ("A Date Night Scent", "Nautica Voyage"),
    "N190": ("Time Well Spent", "Timex Easy Reader"),
    "N199": ("A Little Self-Care", "Tiege Hanley Skin Care Set"),
    "N78": ("Date Night Denim", "Levi's Trucker Jacket"),
    "A33": ("Date Night Boots", "Blundstone Dress Chelsea"),
    "A42": ("A Watch to Remember", "Orient Bambino"),
    # new Valentine's-only items (AI photo: valentines-2027/pins/<id>_ai.jpg)
    "V01": ("Date Night, Decided", "Scratch-Off Date Night Cards"),
    "V02": ("A Gift He'll Wear Daily", "Infinity-Knot Leather Bracelet"),
    "V03": ("Pocket-Size Cologne", "THEMANCODE Solid Cologne Set"),
    "V04": ("Date Night Layer", "Quarter-Zip Cable Knit Sweater"),
    "V05": ("The Cold-Weather Set", "Hat, Scarf and Gloves Set"),
    "V06": ("Dark Wash, Easy Fit", "Urban Star Slim Stretch Jeans"),
    "V07": ("Tune Out, Tune In", "Sony WH-1000XM4C Headphones"),
    "V08": ("A Tech Gift He'll Wear", "Ray-Ban Meta Smart Glasses"),
    "V09": ("Tough Enough for Him", "Casio G-Shock GA-2100"),
    "V10": ("A Scent Worth Splurging On", "Versace Eros Eau de Toilette"),
    "V11": ("Date Night Button-Down", "Black Button-Down Shirt"),  # under review: big & tall sizes only
    "V12": ("Gloves He'll Keep", "OZERO Leather Touchscreen Gloves"),
    # real Fanatics photo, not AI: py -3 make_valentine_pin.py V13 --photo valentines-2027/pins/V13_tee.jpg
    "V13": ("For the Bills Fan", "Josh Allen Player Hype Tee"),
}


def serif(size):
    f = ImageFont.truetype(FONT_SERIF, size)
    try:
        f.set_variation_by_name("Bold")
    except Exception:
        pass
    return f


def sans(size):
    for p in SANS_TTF:
        if os.path.isfile(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def heart_pts(cx, cy, size, n=48):
    """Smooth heart outline; `size` is roughly the half-width."""
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n
        x = 16 * math.sin(t) ** 3
        y = -(13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))
        pts.append((cx + x * size / 16, cy + y * size / 16))
    return pts


def heart(d, cx, cy, size, fill, s=1):
    d.polygon(heart_pts(cx * s, cy * s, size * s), fill=fill)


def star(d, cx, cy, size, fill, s=1):
    pts = []
    for i in range(8):
        a = math.pi / 4 * i
        r = size if i % 2 == 0 else size * 0.2
        pts.append(((cx + r * math.cos(a)) * s, (cy + r * math.sin(a)) * s))
    d.polygon(pts, fill=fill)


def spaced(d, xy, text, font, fill, track, anchor_center=False):
    """Text with letter spacing; optionally centred on xy[0]."""
    widths = [d.textlength(c, font=font) for c in text]
    total = sum(widths) + track * (len(text) - 1)
    x, y = xy
    if anchor_center:
        x -= total / 2
    for c, w in zip(text, widths):
        d.text((x, y), c, font=font, fill=fill)
        x += w + track
    return total


def background():
    bg = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(bg)
    for y in range(H):
        t = y / H
        c = tuple(round(CRIMSON[i] * (1 - t) + WINE[i] * t) for i in range(3))
        d.line([(0, y), (W, y)], fill=c)
    pat = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    pd = ImageDraw.Draw(pat)
    row = 0
    for y in range(40, H, 78):
        for x in range(-30 + (39 if row % 2 else 0), W + 40, 78):
            heart(pd, x, y, 15, (255, 200, 215, 34), S)
        row += 1
    pat = pat.resize((W, H), Image.LANCZOS)
    bg = bg.convert("RGBA")
    bg.alpha_composite(pat)
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse([-150, 120, W + 150, 1180], fill=(255, 120, 150, 70))
    bg.alpha_composite(glow.filter(ImageFilter.GaussianBlur(120)))
    return bg


def banner(img):
    """Cream banner with a scalloped lower edge, the logo and the title."""
    L = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(L)
    top, bot = 0, 150
    d.rectangle([0, top * S, W * S, bot * S], fill=CREAM + (255,))
    r = 25
    for cx in range(r, W + r, 2 * r):
        d.ellipse([(cx - r) * S, (bot - r) * S, (cx + r) * S, (bot + r) * S], fill=CREAM + (255,))
    d.rectangle([0, (bot - 2) * S, W * S, (bot + 2) * S], fill=CREAM + (255,))
    # thin crimson stitching just inside the scalloped edge
    for cx in range(r, W + r, 2 * r):
        d.arc([(cx - r + 7) * S, (bot - r + 7) * S, (cx + r - 7) * S, (bot + r - 7) * S], 10, 170, fill=CRIMSON + (255,), width=2 * S)
    # banner shadow
    sh = Image.new("RGBA", L.size, (0, 0, 0, 0))
    sh.paste((0, 0, 0, 120), mask=L.split()[3])
    sh = sh.resize((W, H), Image.LANCZOS).filter(ImageFilter.GaussianBlur(10))
    shifted = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    shifted.alpha_composite(sh, (0, 8))
    img.alpha_composite(shifted)
    img.alpha_composite(L.resize((W, H), Image.LANCZOS))
    d = ImageDraw.Draw(img)
    # logo in a gold ring, left
    with Image.open(LOGO) as lg:
        lg = lg.convert("RGB").crop((20, 20, 492, 492)).resize((112, 112), Image.LANCZOS)
    mask = Image.new("L", (112 * S, 112 * S), 0)
    ImageDraw.Draw(mask).ellipse([0, 0, 112 * S - 1, 112 * S - 1], fill=255)
    mask = mask.resize((112, 112), Image.LANCZOS)
    ring = Image.new("RGBA", (128 * S, 128 * S), (0, 0, 0, 0))
    ImageDraw.Draw(ring).ellipse([0, 0, 128 * S - 1, 128 * S - 1], fill=GOLD + (255,))
    ring = ring.resize((128, 128), Image.LANCZOS)
    img.alpha_composite(ring, (46, 8))
    img.paste(lg, (54, 16), mask)
    # title
    tf = serif(66)
    title = "Valentine's Day"
    tw = d.textlength(title, font=tf)
    cx = W / 2
    d.text((cx - tw / 2, 16), title, font=tf, fill=CRIMSON)
    spaced(d, (cx, 100), "GIFTS FOR HIM", sans(25), DEEP, 7, anchor_center=True)
    hl = Image.new("RGBA", (W * S, 150 * S), (0, 0, 0, 0))
    hd = ImageDraw.Draw(hl)
    heart(hd, 920, 62, 30, CRIMSON + (255,), S)
    heart(hd, 958, 100, 15, ROSE + (255,), S)
    heart(hd, 888, 108, 11, BLUSH + (255,), S)
    img.alpha_composite(hl.resize((W, 150), Image.LANCZOS), (0, 0))


def photo_frame(img, photo):
    x0, y0, x1, y1 = 70, 215, 930, 1070
    pw, ph = x1 - x0, y1 - y0
    photo = ImageOps.exif_transpose(photo).convert("RGB")
    s = max(pw / photo.width, ph / photo.height)
    p = photo.resize((round(photo.width * s), round(photo.height * s)), Image.LANCZOS)
    ox = (p.width - pw) // 2
    oy = round((p.height - ph) * 0.4)
    p = p.crop((ox, oy, ox + pw, oy + ph))
    # frame (cream) with a soft shadow, photo inset in a rounded rectangle
    pad = 14
    fr = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    fd = ImageDraw.Draw(fr)
    fd.rounded_rectangle([(x0 - pad) * S, (y0 - pad) * S, (x1 + pad) * S, (y1 + pad) * S], radius=48 * S, fill=CREAM + (255,))
    fd.rounded_rectangle([(x0 - pad + 6) * S, (y0 - pad + 6) * S, (x1 + pad - 6) * S, (y1 + pad - 6) * S], radius=42 * S, outline=ROSE + (255,), width=3 * S)
    frs = fr.resize((W, H), Image.LANCZOS)
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sh.paste((0, 0, 0, 150), mask=frs.split()[3])
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(16)), (0, 12))
    img.alpha_composite(frs)
    m = Image.new("L", (pw * S, ph * S), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, pw * S - 1, ph * S - 1], radius=34 * S, fill=255)
    m = m.resize((pw, ph), Image.LANCZOS)
    img.paste(p, (x0, y0), m)
    # gentle rose tint at the bottom edge of the photo so it sits in the design
    tint = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
    td = ImageDraw.Draw(tint)
    for i in range(160):
        td.line([(0, ph - 1 - i), (pw, ph - 1 - i)], fill=(196, 24, 66, round(70 * (1 - i / 160) ** 2)))
    tm = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
    tm.paste(tint, (0, 0), m)
    img.alpha_composite(tm, (x0, y0))


def hearts_layer(seed):
    """Floating hearts and sparkles, a big cluster on the frame's upper-right corner."""
    L = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(L)
    rnd = random.Random(seed)
    # corner cluster over the frame
    heart(d, 905, 235, 52, CRIMSON + (255,), S)
    heart(d, 905, 235, 52, (0, 0, 0, 0), S)
    for cx, cy, sz, col in [(912, 232, 50, CRIMSON), (846, 208, 28, ROSE), (962, 292, 26, BLUSH), (806, 252, 14, CREAM)]:
        heart(d, cx, cy, sz + 4, CREAM + (255,), S)
        heart(d, cx, cy, sz, col + (255,), S)
    for cx, cy, sz, col in [(92, 1068, 34, ROSE), (150, 1098, 17, BLUSH), (44, 1010, 18, CREAM)]:
        heart(d, cx, cy, sz + 3, CREAM + (255,), S)
        heart(d, cx, cy, sz, col + (255,), S)
    # scattered small ones in the margins and lower area
    spots = []
    while len(spots) < 22:
        x, y = rnd.randint(16, W - 16), rnd.randint(170, 1490)
        in_photo = 56 < x < 944 and 200 < y < 1084
        in_plate = 40 < x < 960 and 1120 < y < 1400
        in_footer = 220 < x < 780 and y > 1415
        if in_photo or in_plate or in_footer:
            continue
        spots.append((x, y))
    for x, y in spots:
        col = rnd.choice([ROSE, BLUSH, CREAM, GOLD]) + (rnd.randint(150, 235),)
        if rnd.random() < 0.7:
            heart(d, x, y, rnd.randint(8, 20), col, S)
        else:
            star(d, x, y, rnd.randint(9, 18), col, S)
    return L.resize((W, H), Image.LANCZOS)


def plate(img, headline, product):
    """Crimson ribbon banner with folded tails; headline in cream, product in blush."""
    L = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(L)
    x0, x1, y0, y1 = 130, 870, 1118, 1338
    # tails (behind), with a V notch
    for sx, dirn in ((x0, -1), (x1, 1)):
        ox = sx + dirn * 18
        far = sx + dirn * 96
        pts = [(ox, y0 + 34), (far, y0 + 34), (far - dirn * 34, y0 + 34 + 92), (far, y1 + 34), (ox, y1 + 34)]
        d.polygon([(a * S, b * S) for a, b in pts], fill=DEEP + (255,))
        d.polygon([(a * S, b * S) for a, b in [(sx, y1 - 0), (ox, y1 + 34), (sx + dirn * 38 * -1 * -1 * 0 + dirn * 0, y1 + 34)]], fill=(70, 6, 24, 255))
    sh = Image.new("RGBA", L.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([x0 * S, (y0 + 12) * S, x1 * S, (y1 + 12) * S], radius=16 * S, fill=(0, 0, 0, 150))
    d.rounded_rectangle([x0 * S, y0 * S, x1 * S, y1 * S], radius=16 * S, fill=CRIMSON + (255,))
    d.rounded_rectangle([(x0 + 14) * S, (y0 + 14) * S, (x1 - 14) * S, (y1 - 14) * S], radius=10 * S, outline=GOLD + (255,), width=3 * S)
    out = L.resize((W, H), Image.LANCZOS)
    shadow = sh.resize((W, H), Image.LANCZOS).filter(ImageFilter.GaussianBlur(12))
    img.alpha_composite(shadow)
    img.alpha_composite(out)
    d = ImageDraw.Draw(img)
    # text
    size = 70
    while size > 44 and d.textlength(headline, font=serif(size)) > 600:
        size -= 2
    hf = serif(size)
    lines = [headline]
    if d.textlength(headline, font=hf) > 600:
        words, a, b = headline.split(), "", ""
        for w in words:
            if d.textlength((a + " " + w).strip(), font=hf) <= 600 and not b:
                a = (a + " " + w).strip()
            else:
                b = (b + " " + w).strip()
        lines = [a, b]
    cx = (x0 + x1) / 2
    ty = 1160 if len(lines) == 1 else 1146
    for ln in lines:
        d.text((cx - d.textlength(ln, font=hf) / 2, ty), ln, font=hf, fill=CREAM)
        ty += round(size * 1.12)
    pf = sans(28)
    pw = d.textlength(product, font=pf)
    py = 1280
    d.text((cx - pw / 2, py), product, font=pf, fill=BLUSH)
    hl = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    hd = ImageDraw.Draw(hl)
    heart(hd, cx - pw / 2 - 30, py + 18, 10, ROSE + (255,), S)
    heart(hd, cx + pw / 2 + 30, py + 18, 10, ROSE + (255,), S)
    img.alpha_composite(hl.resize((W, H), Image.LANCZOS))


def footer(img):
    d = ImageDraw.Draw(img)
    spaced(d, (W / 2, 1432), "THATFOOTBALL12", sans(26), CREAM, 9, anchor_center=True)
    spaced(d, (W / 2, 1468), "MEN'S GIFT GUIDE", sans(18), BLUSH, 6, anchor_center=True)


def render(photo_path, headline, product):
    img = background()
    banner(img)
    with Image.open(photo_path) as src:
        photo_frame(img, src)
    img.alpha_composite(hearts_layer(hash(headline) & 0xFFFF))
    plate(img, headline, product)
    footer(img)
    return img.convert("RGB")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0].strip())
    ap.add_argument("cards", nargs="+")
    ap.add_argument("--photo", help="source photo instead of holiday-2026/pins/<id>_ai.jpg (one card only)")
    args = ap.parse_args()
    if args.photo and len(args.cards) > 1:
        ap.error("--photo takes one card")
    os.makedirs(OUT_DIR, exist_ok=True)
    for c in args.cards:
        if c not in PINS:
            ap.error(f"{c} has no headline in PINS")
        src = args.photo or os.path.join(SRC_DIR, f"{c}_ai.jpg")
        if not args.photo and not os.path.exists(src):
            src = os.path.join(OUT_DIR, f"{c}_ai.jpg")
        img = render(src, *PINS[c])
        out = os.path.join(OUT_DIR, f"{c}_val.jpg")
        img.save(out, "JPEG", quality=88, optimize=True, progressive=True)
        print("made", os.path.relpath(out, REPO))


if __name__ == "__main__":
    main()
