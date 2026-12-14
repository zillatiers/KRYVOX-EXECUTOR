"""kryvox.brand — generate the KRYVOX icon system with PIL, no external assets.

Palette
    void     #05060C   deep background
    ink      #0C0E1A   panel
    violet   #6E4BFF   structural accent
    cyan     #00E5FF   primary neon
    magenta  #FF2D8E   secondary neon
    mint     #24F0C8   success
"""
from __future__ import annotations

import math
from PIL import Image, ImageDraw, ImageFilter

VOID = (5, 6, 12, 255)
INK = (12, 14, 26, 255)
VIOLET = (110, 75, 255, 255)
CYAN = (0, 229, 255, 255)
MAGENTA = (255, 45, 142, 255)
MINT = (36, 240, 200, 255)


def _lerp(a, b, t):
    return tuple(int(a[i] * (1 - t) + b[i] * t) for i in range(4))


def _radial(size, stops):
    """stops: list of (t, rgba) sorted by t; t in 0..1 measured from center."""
    w, h = size
    img = Image.new("RGBA", size, (0, 0, 0, 0))
    px = img.load()
    cx, cy = (w - 1) / 2, (h - 1) / 2
    rmax = math.hypot(cx, cy) or 1.0
    for y in range(h):
        for x in range(w):
            t = math.hypot(x - cx, y - cy) / rmax
            c = stops[-1][1]
            for i in range(len(stops) - 1):
                a, b = stops[i], stops[i + 1]
                if a[0] <= t <= b[0]:
                    f = (t - a[0]) / max(b[0] - a[0], 1e-6)
                    c = _lerp(a[1], b[1], f)
                    break
            px[x, y] = c
    return img


def _diagonal_gradient(size, a, b):
    w, h = size
    img = Image.new("RGBA", size, (0, 0, 0, 0))
    px = img.load()
    d = w + h
    for y in range(h):
        for x in range(w):
            t = (x + y) / d
            px[x, y] = _lerp(a, b, t)
    return img


def _rounded_mask(size, radius):
    m = Image.new("L", size, 0)
    d = ImageDraw.Draw(m)
    d.rounded_rectangle([0, 0, size[0] - 1, size[1] - 1], radius=radius, fill=255)
    return m


def _k_mark(canvas_size, scale=1.0, glow=True):
    """KRYVOX K mark: two chevrons + a stem, neon gradient."""
    S = canvas_size
    s = int(S * scale)
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # geometry relative to center
    cx, cy = S / 2, S / 2
    stem_w = s * 0.115
    stem_h = s * 0.62
    arm = s * 0.42

    def quad(pts, fill):
        d.polygon([(cx + x, cy + y) for x, y in pts], fill=fill)

    # stem
    sx0 = -stem_w * 1.85
    quad([(sx0, -stem_h / 2), (sx0 + stem_w, -stem_h / 2),
          (sx0 + stem_w, stem_h / 2), (sx0, stem_h / 2)], CYAN)

    # upper chevron  (rises to the right)
    th = stem_w * 0.95
    kx = sx0 + stem_w
    quad([(kx, -th / 2), (kx + arm, -stem_h * 0.62), (kx + arm + th * .55, -stem_h * 0.62),
          (kx + th * 0.15, -th / 2)], (150, 240, 255, 255))

    # lower chevron  (falls to the right)
    quad([(kx, th / 2), (kx + arm, stem_h * 0.62), (kx + arm + th * .55, stem_h * 0.62),
          (kx + th * 0.15, th / 2)], (255, 120, 190, 255))

    if not glow:
        return img

    # neon bloom
    a = img.split()[3]
    bloom_src = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    bloom_src.paste(img, (0, 0), a)
    bloom = bloom_src.filter(ImageFilter.GaussianBlur(max(1, S // 40)))
    out = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    out = Image.alpha_composite(out, bloom)
    out = Image.alpha_composite(out, bloom)
    out = Image.alpha_composite(out, img)
    return out


def make_icon(px: int = 1024) -> Image.Image:
    """Square app icon: dark glass plate, diagonal grid, cyan/magenta K."""
    base = _diagonal_gradient((px, px), (10, 11, 22, 255), (26, 14, 52, 255))
    # radial violet glow behind the mark
    glow = _radial((px, px), [
        (0.0, (90, 60, 220, 70)),
        (0.45, (50, 30, 140, 40)),
        (1.0, (0, 0, 0, 0)),
    ])
    base = Image.alpha_composite(base, glow)

    # fine diagonal hatch, low alpha
    grid = Image.new("RGBA", (px, px), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grid)
    step = max(8, px // 28)
    for x in range(-px, px * 2, step):
        gd.line([(x, 0), (x + px, px)], fill=(120, 200, 255, 12), width=max(1, px // 512))
    base = Image.alpha_composite(base, grid)

    mark = _k_mark(px, scale=0.78)
    base = Image.alpha_composite(base, mark)

    mask = _rounded_mask((px, px), radius=int(px * 0.225))
    out = Image.new("RGBA", (px, px), (0, 0, 0, 0))
    out.paste(base, (0, 0), mask)

    # hairline rim
    rim = ImageDraw.Draw(out)
    rim.rounded_rectangle([1, 1, px - 2, px - 2], radius=int(px * 0.225),
                          outline=(120, 230, 255, 70), width=max(1, px // 256))
    return out


def make_logo(px: int = 600) -> Image.Image:
    """Transparent logo — mark only, used for in-menu branding."""
    plate = Image.new("RGBA", (px, px), (0, 0, 0, 0))
    halo = _radial((px, px), [
        (0.0, (0, 229, 255, 46)),
        (0.5, (110, 75, 255, 28)),
        (1.0, (0, 0, 0, 0)),
    ])
    plate = Image.alpha_composite(plate, halo)
    return Image.alpha_composite(plate, _k_mark(px, scale=0.84))


def make_preview(w: int, h: int, label: str = "KRYVOX") -> Image.Image:
    """Dark product shot used in the theme picker tiles."""
    img = _diagonal_gradient((w, h), (7, 8, 16, 255), (22, 12, 44, 255))
    d = ImageDraw.Draw(img)

    # grid
    step = max(24, w // 40)
    for x in range(0, w, step):
        d.line([(x, 0), (x, h)], fill=(80, 160, 255, 10))
    for y in range(0, h, step):
        d.line([(0, y), (w, y)], fill=(80, 160, 255, 10))

    # soft horizon
    for y in range(h):
        t = y / max(h - 1, 1)
        a = int(28 * (t ** 2))
        if a:
            d.line([(0, y), (w, y)], fill=(90, 40, 200, a))

    # centred mark
    side = int(min(w, h) * 0.55)
    mark = _k_mark(side, scale=1.0)
    img.alpha_composite(mark, ((w - side) // 2, int((h - side) * 0.42)))

    # neon rule
    d.rectangle([0, h - max(2, h // 90), w, h], fill=CYAN)
    d.rectangle([0, 0, w, max(2, h // 90)], fill=MAGENTA)

    return img


def make_hub_banner(w: int = 1600, h: int = 400) -> Image.Image:
    """Wide banner for README / cover art."""
    img = _diagonal_gradient((w, h), (4, 5, 12, 255), (18, 10, 40, 255))
    d = ImageDraw.Draw(img)
    for x in range(0, w, 3):
        a = int(22 * (0.5 + 0.5 * math.sin(x / 90)))
        d.line([(x, 0), (x, h)], fill=(0, 229, 255, a))
    d.rectangle([0, h - 6, w, h], fill=CYAN)
    d.rectangle([0, 0, w, 6], fill=MAGENTA)
    side = int(h * 0.7)
    mark = _k_mark(side)
    img.alpha_composite(mark, (int(w * 0.06), int((h - side) / 2)))
    return img


if __name__ == "__main__":
    import os
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
    os.makedirs(out, exist_ok=True)
    make_icon(1024).save(os.path.join(out, "kryvox-1024.png"))
    make_logo(600).save(os.path.join(out, "kryvox-logo.png"))
    make_preview(1920, 1080).save(os.path.join(out, "kryvox-preview.png"))
    make_hub_banner().save(os.path.join(out, "kryvox-banner.png"))
    print("brand assets written to", out)
