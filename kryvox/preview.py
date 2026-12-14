"""kryvox.preview — before/after contact sheets for the theme + icon system.

Emits:
  dist/preview-icons.png     dlt.zip atlas, stock vs themed (grid)
  dist/preview-brand.png     app icon, logo, preview tiles
  dist/preview-hub.png       mock of the KRYVOX Hub window (design reference)
"""
from __future__ import annotations

import io
import os
import zipfile

from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST = os.path.join(ROOT, "dist")
SRC_ATLAS = os.path.join(ROOT, "delta-2748", "Payload", "Roblox.app", "gloop", "dlt.zip")
OUT_ATLAS = os.path.join(ROOT, "build", "KRYVOX.app", "gloop", "dlt.zip")
ASSETS = os.path.join(ROOT, "kryvox", "assets")

BG = (8, 9, 18, 255)
PANEL = (16, 18, 32, 255)
LINE = (44, 50, 80, 255)
TEXT = (232, 240, 255, 255)
DIM = (130, 142, 172, 255)
CYAN = (0, 229, 255, 255)
MAGENTA = (255, 45, 142, 255)

CELL = 96
PAD = 14
LABEL = 18


def _cell(src_im, size=CELL):
    im = src_im.convert("RGBA")
    im.thumbnail((size, size), Image.LANCZOS)
    tile = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    tile.alpha_composite(im, ((size - im.width) // 2, (size - im.height) // 2))
    return tile


def icons_sheet():
    za = zipfile.ZipFile(SRC_ATLAS)
    zb = zipfile.ZipFile(OUT_ATLAS)
    names = [i.filename for i in za.infolist() if i.filename.lower().endswith(".png")]
    names.sort()

    cols = 6
    rows = (len(names) + cols - 1) // cols
    cw = CELL * 2 + PAD * 3
    ch = CELL + LABEL + PAD * 2
    W = cols * cw + PAD
    H = rows * ch + 96

    img = Image.new("RGBA", (W, H), BG)
    d = ImageDraw.Draw(img)

    # header
    d.rectangle([0, 0, W, 4], fill=CYAN)
    d.text((PAD, 24), "menu atlas  \u00b7  stock (left)   \u2192   KRYVOX (right)", fill=TEXT)
    y = 64

    for i, name in enumerate(names):
        col, row = i % cols, i // cols
        x = PAD + col * cw
        yy = y + row * ch

        try:
            a = Image.open(io.BytesIO(za.read(name)))
        except Exception:
            a = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
        try:
            b = Image.open(io.BytesIO(zb.read(name)))
        except Exception:
            b = Image.new("RGBA", (64, 64), (0, 0, 0, 0))

        for k, im in ((0, a), (1, b)):
            tile = _cell(im)
            bx = x + PAD + k * (CELL + PAD)
            d.rounded_rectangle([bx - 4, yy - 4, bx + CELL + 4, yy + CELL + 4],
                                radius=10, fill=PANEL, outline=LINE)
            img.alpha_composite(tile, (bx, yy))

        label = name if len(name) < 22 else name[:19] + "..."
        d.text((x + PAD, yy + CELL + 6), label, fill=DIM)

    img.save(os.path.join(DIST, "preview-icons.png"))
    print("dist/preview-icons.png", img.size)


def brand_sheet():
    icon = Image.open(os.path.join(ASSETS, "kryvox-1024.png")).convert("RGBA")
    logo = Image.open(os.path.join(ASSETS, "kryvox-logo.png")).convert("RGBA")
    banner = Image.open(os.path.join(ASSETS, "kryvox-banner.png")).convert("RGBA")
    preview = Image.open(os.path.join(ASSETS, "kryvox-preview.png")).convert("RGBA")

    W = 1080
    H = 1010
    img = Image.new("RGBA", (W, H), BG)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 4], fill=MAGENTA)

    # big icon
    img.alpha_composite(icon.resize((280, 280), Image.LANCZOS), (40, 46))
    # sizes at real device scale
    sizes = [180, 152, 120, 87, 58, 40]
    x = 40
    for s in sizes:
        im = icon.resize((s, s), Image.LANCZOS)
        img.alpha_composite(im, (x, 360))
        d.text((x, 360 + s + 6), f"{s}px", fill=DIM)
        x += s + 22

    # logo on dark
    box = Image.new("RGBA", (320, 260), (10, 12, 24, 255))
    l = logo.copy()
    l.thumbnail((200, 200), Image.LANCZOS)
    box.alpha_composite(l, ((320 - l.width) // 2, (260 - l.height) // 2))
    dd = ImageDraw.Draw(box)
    dd.rounded_rectangle([0, 0, 319, 259], radius=16, outline=LINE, width=1)
    img.alpha_composite(box, (380, 46))

    # preview tile
    pv = preview.resize((520, 292), Image.LANCZOS)
    img.alpha_composite(pv, (40, 590))
    d.rounded_rectangle([40, 590, 560, 882], radius=12, outline=LINE, width=1)

    # banner
    bn = banner.resize((480, 120), Image.LANCZOS)
    img.alpha_composite(bn, (580, 650))
    d.rounded_rectangle([580, 650, 1060, 770], radius=12, outline=LINE, width=1)

    d.text((40, 16), "KRYVOX  \u00b7  brand sheet", fill=TEXT)
    d.text((580, 790), "palette", fill=TEXT)
    swatches = [(CYAN, "cyan #00E5FF"), (MAGENTA, "magenta #FF2D8E"),
                ((123, 92, 255, 255), "violet #7B5CFF"), ((36, 240, 200, 255), "mint #24F0C8"),
                ((5, 6, 12, 255), "void #05060C")]
    for i, (c, n) in enumerate(swatches):
        yy = 814 + i * 26
        d.rounded_rectangle([580, yy, 604, yy + 20], radius=4, fill=c, outline=LINE)
        d.text((614, yy + 3), n, fill=DIM)

    img.save(os.path.join(DIST, "preview-brand.png"))
    print("dist/preview-brand.png", img.size)


def hub_mock():
    """Static mock of the Hub window for docs; mirrors the Lua layout."""
    W, H = 1080, 700
    img = Image.new("RGBA", (W, H), (18, 20, 34, 255))
    d = ImageDraw.Draw(img)

    # faint game behind
    for y in range(H):
        t = y / H
        d.line([(0, y), (W, y)], fill=(int(20 + 24 * t), int(22 + 10 * t), int(30 + 40 * t), 255))

    # window
    win = [90, 60, 990, 640]
    d.rounded_rectangle(win, radius=18, fill=(10, 12, 24, 255), outline=(44, 50, 80, 255))
    d.line([win[0] + 20, win[1], win[2] - 20, win[1]], fill=CYAN, width=2)

    # titlebar
    d.rectangle([win[0] + 22, win[1] + 18, win[0] + 50, win[1] + 46], fill=(5, 6, 12, 255), outline=CYAN)
    d.line([win[0] + 32, win[1] + 24, win[0] + 32, win[1] + 40], fill=CYAN, width=3)
    d.line([win[0] + 40, win[1] + 24, win[0] + 44, win[1] + 31], fill=TEXT, width=3)
    d.line([win[0] + 40, win[1] + 40, win[0] + 44, win[1] + 33], fill=MAGENTA, width=3)

    d.text((win[0] + 60, win[1] + 18), "KRYVOX", fill=TEXT)
    d.text((win[0] + 60, win[1] + 36), "executor shell", fill=DIM)

    # connected chip
    d.rounded_rectangle([win[0] + 170, win[1] + 22, win[0] + 264, win[1] + 44],
                        radius=11, fill=(17, 19, 34, 255), outline=LINE)
    d.ellipse([win[0] + 182, win[1] + 30, win[0] + 190, win[1] + 38], fill=(36, 240, 200, 255))
    d.text((win[0] + 198, win[1] + 27), "CONNECTED", fill=(36, 240, 200, 255))

    # close
    d.rounded_rectangle([win[2] - 48, win[1] + 22, win[2] - 22, win[1] + 48],
                        radius=8, fill=(17, 19, 34, 255))
    d.text((win[2] - 38, win[1] + 27), "\u00d7", fill=DIM)

    # sidebar
    labels = ["\u041a  Home", "S  Scripts", ">  Console", "G  Settings"]
    for i, l in enumerate(labels):
        y = win[1] + 78 + i * 50
        active = i == 0
        d.rounded_rectangle([win[0] + 20, y, win[0] + 168, y + 42], radius=10,
                            fill=(22, 25, 44, 255) if active else (17, 19, 34, 255),
                            outline=(44, 50, 80, 255) if not active else None)
        if active:
            d.rounded_rectangle([win[0] + 20, y + 12, win[0] + 23, y + 30], radius=2, fill=CYAN)
        d.text((win[0] + 36, y + 15), l, fill=TEXT if active else DIM)

    # version plate
    d.rounded_rectangle([win[0] + 20, win[3] - 58, win[0] + 168, win[3] - 18],
                        radius=10, outline=LINE)
    d.text((win[0] + 32, win[3] - 52), "KRYVOX 1.0", fill=TEXT)
    d.text((win[0] + 32, win[3] - 36), "iPad \u00b7 build 2.748", fill=DIM)

    # hero
    hx, hy, hx2 = win[0] + 194, win[1] + 78, win[2] - 22
    d.rounded_rectangle([hx, hy, hx2, hy + 128], radius=14, fill=(17, 19, 34, 255), outline=LINE)
    d.rounded_rectangle([hx + 14, hy + 12, hx + 17, hy + 116], radius=2, fill=CYAN)
    d.text((hx + 30, hy + 20), "READY TO INJECT", fill=TEXT)
    d.text((hx + 30, hy + 42), "Editor buffer executes in the game's Luau state.", fill=DIM)

    stats = [("61", "FPS"), ("operator", "ACCOUNT"), ("LUAU", "ENGINE")]
    for i, (v, l) in enumerate(stats):
        x = hx + 30 + i * 105
        d.text((x, hy + 76), v, fill=TEXT)
        d.text((x, hy + 92), l, fill=DIM)

    d.rounded_rectangle([hx2 - 172, hy + 20, hx2 - 22, hy + 60], radius=10, fill=CYAN)
    d.text((hx2 - 118, hy + 32), "EXECUTE", fill=(5, 6, 12, 255))
    d.rounded_rectangle([hx2 - 172, hy + 70, hx2 - 22, hy + 98], radius=8,
                        fill=(5, 6, 12, 255), outline=LINE)
    d.text((hx2 - 108, hy + 78), "CLEAR", fill=DIM)

    # editor
    ey = hy + 142
    d.rounded_rectangle([hx, ey, hx2, win[3] - 26], radius=14, fill=(5, 6, 12, 255), outline=LINE)
    d.text((hx + 16, ey + 12), "EDITOR  \u00b7  buffer", fill=DIM)
    code = [
        "-- KRYVOX buffer",
        "local L = game:GetService(\"Lighting\")",
        "L.Brightness = 3",
        "L.ClockTime = 14",
        "print(\"[KVX] fullbright on\")",
    ]
    for i, line in enumerate(code):
        color = DIM if i == 0 else TEXT
        d.text((hx + 16, ey + 42 + i * 20), line, fill=color)

    img.save(os.path.join(DIST, "preview-hub.png"))
    print("dist/preview-hub.png", img.size)


if __name__ == "__main__":
    os.makedirs(DIST, exist_ok=True)
    icons_sheet()
    brand_sheet()
    hub_mock()
