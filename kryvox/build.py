"""kryvox.build — strip Delta, rebrand to KRYVOX, theme the menu atlas, repack.

Inputs
    ../delta-2748/Payload/Roblox.app     clean 2.748.1526 payload
    assets/*.png                          brand art (see brand.py)
    hub/KRYVOX_Hub.lua                    new in-game UI (shipped separately)

Outputs
    ../build/KRYVOX.app
    ../dist/KRYVOX-<version>.ipa
    ../dist/KRYVOX_Hub.lua                (copy of hub script)
    ../dist/build-report.txt

Run:
    python kryvox/build.py
"""
from __future__ import annotations

import hashlib
import io
import os
import plistlib
import shutil
import sys
import zipfile

from PIL import Image, ImageChops

import inject

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC_APP = os.path.join(ROOT, "delta-2748", "Payload", "Roblox.app")
ASSETS = os.path.join(HERE, "assets")
BUILD = os.path.join(ROOT, "build")
DIST = os.path.join(ROOT, "dist")
APP = os.path.join(BUILD, "KRYVOX.app")

BRAND = "KRYVOX"
NEW_BUNDLE_ID = "gg.kryvox.mobile"
MIN_IOS = "14.0"

# Neon gradient applied to white glyph icons so the engine's per-slot tint
# still drives brightness, but the menu reads as KRYVOX.
GRAD_A = (0, 229, 255)      # cyan
GRAD_B = (123, 92, 255)     # violet
GRAD_C = (255, 45, 142)     # magenta

# Never restyle these — they are photos / previews / semantic status colours.
KEEP_AS_IS = {
    "NewUI.png", "OldUI.png",
    "i1", "i2", "i3", "i4", "i5", "i6", "i7", "i8", "i9",
    "i11", "i12", "i13", "i14", "i15", "i16", "i17", "i18",
    "Error.png", "ErrorNotify.png", "Warning.png", "WarningRed.png",
    "SuccessNotify.png", "Tick.png", "InfoNotify.png", "SheildNotify.png",
    "AutoExecNotify.png", "Discord.png", "Telegram.png",
}

JUNK_FILES = [
    "ARCHITECTURE.md",
    "README.md",
]


# ---------------------------------------------------------------- utilities

def log(msg=""):
    print(msg)
    REPORT.append(msg)


REPORT: list[str] = []


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def gradient_rgba(size, a, b, c):
    w, h = size
    img = Image.new("RGBA", size)
    px = img.load()
    d = (w - 1) + (h - 1) or 1
    for y in range(h):
        for x in range(w):
            t = (x + y) / d
            if t < 0.5:
                f = t * 2
                col = tuple(int(a[i] * (1 - f) + b[i] * f) for i in range(3))
            else:
                f = (t - 0.5) * 2
                col = tuple(int(b[i] * (1 - f) + c[i] * f) for i in range(3))
            px[x, y] = (*col, 255)
    return img


def theme_icon(src_path: bytes, dst_path: str):
    """Recolour a white-glyph RGBA icon with the KRYVOX gradient.

    Alpha shape is preserved exactly; only RGB is rewritten, so layout and
    hit-testing inside the engine are untouched.
    """
    im = Image.open(io.BytesIO(src_path))
    mode = im.mode
    im = im.convert("RGBA")
    alpha = im.split()[3]
    grad = gradient_rgba(im.size, GRAD_A, GRAD_B, GRAD_C)
    out = Image.new("RGBA", im.size, (0, 0, 0, 0))
    out.paste(grad, (0, 0), alpha)
    # keep the original luminance so antialiased edges still fade
    if mode == "LA":
        out = out.convert("LA")
    out.save(dst_path, "PNG", optimize=True)


def resize_icon(src: Image.Image, size: int) -> Image.Image:
    return src.resize((size, size), Image.LANCZOS)


# ---------------------------------------------------------------- dlt.zip

def build_menu_atlas(dest_zip: str, report_lines: list[str]):
    src = os.path.join(SRC_APP, "gloop", "dlt.zip")
    brand_logo = Image.open(os.path.join(ASSETS, "kryvox-logo.png")).convert("RGBA")
    preview = Image.open(os.path.join(ASSETS, "kryvox-preview.png")).convert("RGBA")
    reworked = 0
    carried = 0

    with zipfile.ZipFile(src) as zin, \
            zipfile.ZipFile(dest_zip, "w", zipfile.ZIP_DEFLATED) as zout:
        for info in zin.infolist():
            name = info.filename
            data = zin.read(name)

            if name in ("logo.png",):
                buf = io.BytesIO()
                brand_logo.resize((600, 600), Image.LANCZOS).save(buf, "PNG", optimize=True)
                data = buf.getvalue()
                reworked += 1
            elif name in ("NewUI.png", "OldUI.png"):
                buf = io.BytesIO()
                variant = preview.copy()
                if name == "OldUI.png":
                    # second tile: rotated hue so the two options read apart
                    r, g, b, a = variant.split()
                    variant = Image.merge("RGBA", (b, r, g, a))
                variant.resize((1920, 1080), Image.LANCZOS).save(buf, "PNG", optimize=True)
                data = buf.getvalue()
                reworked += 1
            elif name.endswith(".png") and name not in KEEP_AS_IS:
                buf = io.BytesIO()
                tmp = os.path.join(BUILD, "_icon.png")
                theme_icon(data, tmp)
                with open(tmp, "rb") as f:
                    data = f.read()
                os.remove(tmp)
                data = _recompress_png(data)
                reworked += 1
            else:
                carried += 1

            zi = zipfile.ZipInfo(name, date_time=info.date_time)
            zi.compress_type = zipfile.ZIP_DEFLATED
            zi.external_attr = 0o644 << 16
            zout.writestr(zi, data)

    report_lines.append(f"  dlt.zip: {reworked} theming edits, {carried} carried")


def _recompress_png(data: bytes) -> bytes:
    im = Image.open(io.BytesIO(data))
    buf = io.BytesIO()
    im.save(buf, "PNG", optimize=True)
    return buf.getvalue()


# ---------------------------------------------------------------- app icons

APP_ICON_TARGETS = {
    "AppIcon60x60@2x.png": 120,
    "AppIcon76x76@2x~ipad.png": 152,
    "AppIcon-Classic60x60@2x.png": 120,
    "AppIcon-Classic76x76@2x~ipad.png": 152,
    "AppIcon-Deprecated60x60@2x.png": 120,
    "AppIcon-Deprecated76x76@2x~ipad.png": 152,
    "AppIcon-Halloween202660x60@2x.png": 120,
    "AppIcon-Halloween202676x76@2x~ipad.png": 152,
}


def install_icons(report_lines: list[str]):
    base = Image.open(os.path.join(ASSETS, "kryvox-1024.png")).convert("RGBA")
    for name, px in APP_ICON_TARGETS.items():
        dst = os.path.join(APP, name)
        resize_icon(base, px).save(dst, "PNG", optimize=True)
    report_lines.append(f"  icons: {len(APP_ICON_TARGETS)} sizes written (primary + alternates)")


# ---------------------------------------------------------------- plist

def rewrite_plist(report_lines: list[str]):
    path = os.path.join(APP, "Info.plist")
    with open(path, "rb") as f:
        pl = plistlib.load(f)

    pl["CFBundleIdentifier"] = NEW_BUNDLE_ID
    pl["CFBundleDisplayName"] = BRAND
    pl["CFBundleName"] = BRAND
    pl["CFBundleExecutable"] = "Roblox"
    pl["MinimumOSVersion"] = MIN_IOS

    # keep primary icon mapping onto the loose PNGs we just wrote
    icons = pl.get("CFBundleIcons", {})
    icons.setdefault("CFBundlePrimaryIcon", {})
    icons["CFBundlePrimaryIcon"]["CFBundleIconFiles"] = ["AppIcon60x60"]
    icons["CFBundlePrimaryIcon"]["CFBundleIconName"] = "AppIcon"
    pl["CFBundleIcons"] = icons

    ipad = pl.get("CFBundleIcons~ipad", {})
    ipad.setdefault("CFBundlePrimaryIcon", {})
    ipad["CFBundlePrimaryIcon"]["CFBundleIconFiles"] = ["AppIcon76x76"]
    ipad["CFBundlePrimaryIcon"]["CFBundleIconName"] = "AppIcon"
    pl["CFBundleIcons~ipad"] = ipad

    # heads-up display name used by AltStore/Esign sheets
    pl["CFBundleDisplayName"] = BRAND

    # drop the Delta-specific url handler scheme if the engine no longer uses it
    urls = pl.get("CFBundleURLTypes", [])
    urls = [u for u in urls if not (
        u.get("CFBundleURLSchemes") and
        any(s.startswith("hac83e1a818") for s in u["CFBundleURLSchemes"]))]
    pl["CFBundleURLTypes"] = urls

    # launch screen: keep the nib (it only paints a background colour)
    if "UILaunchStoryboardName" not in pl:
        pl["UILaunchStoryboardName"] = "LaunchScreen"

    with open(path, "wb") as f:
        plistlib.dump(pl, f, fmt=plistlib.FMT_BINARY, sort_keys=False)

    report_lines.append(f"  Info.plist: bundle={NEW_BUNDLE_ID} name={BRAND} version={pl.get('CFBundleShortVersionString')}")

    rewrite_extension_plists(report_lines)


def rewrite_extension_plists(report_lines: list[str]):
    """Re-prefix every appex bundle id onto the new host id.

    iOS refuses to install an app whose extension identifiers are not
    `<host bundle id>.<suffix>`, so the two PlugIns bundles must move with
    the host or the package installs clean and then fails validation.
    """
    plugins = os.path.join(APP, "PlugIns")
    if not os.path.isdir(plugins):
        return
    for ext in sorted(os.listdir(plugins)):
        plist_path = os.path.join(plugins, ext, "Info.plist")
        if not os.path.isfile(plist_path):
            continue
        with open(plist_path, "rb") as f:
            pl = plistlib.load(f)
        old = pl.get("CFBundleIdentifier", "")
        suffix = old.rsplit(".", 1)[-1] if "." in old else ext.replace(".appex", "")
        pl["CFBundleIdentifier"] = f"{NEW_BUNDLE_ID}.{suffix}"
        pl["CFBundleDisplayName"] = suffix
        pl["CFBundleName"] = suffix
        pl["MinimumOSVersion"] = MIN_IOS
        with open(plist_path, "wb") as f:
            plistlib.dump(pl, f, fmt=plistlib.FMT_BINARY, sort_keys=False)
        report_lines.append(f"  {ext}: bundle={pl['CFBundleIdentifier']}")


# ---------------------------------------------------------------- strip

def strip_tree(report_lines: list[str]):
    removed = []

    for junk in JUNK_FILES:
        p = os.path.join(APP, junk)
        if os.path.isfile(p):
            os.remove(p)
            removed.append(junk)

    def drop_rel(rel):
        p = os.path.join(APP, rel)
        if os.path.isdir(p):
            shutil.rmtree(p)
            removed.append(rel + "/")
        elif os.path.isfile(p):
            os.remove(p)
            removed.append(rel)

    # code-signing debris: Esign/Sideloadly will write fresh signatures
    drop_rel("_CodeSignature")
    drop_rel("SC_Info")
    for framework in os.listdir(os.path.join(APP, "Frameworks")):
        fw = os.path.join(APP, "Frameworks", framework)
        if os.path.isdir(fw):
            for sub in ("_CodeSignature", "SC_Info"):
                p = os.path.join(fw, sub)
                if os.path.isdir(p):
                    shutil.rmtree(p)
                    removed.append(f"Frameworks/{framework}/{sub}/")
    for d in os.listdir(os.path.join(APP, "PlugIns")):
        p = os.path.join(APP, "PlugIns", d)
        if os.path.isdir(p):
            for sub in ("_CodeSignature", "SC_Info"):
                q = os.path.join(p, sub)
                if os.path.isdir(q):
                    shutil.rmtree(q)
                    removed.append(f"PlugIns/{d}/{sub}/")

    report_lines.append(f"  stripped: {len(removed)} entries")
    for r in removed:
        report_lines.append(f"    - {r}")


# ---------------------------------------------------------------- key gate

def install_key_bypass(report_lines: list[str]):
    """Ship KRYVOXAuth.dylib and point the main binary at it.

    The dylib installs itself from __DATA,__mod_init_func, silences the
    engine's app-lifecycle observer, and wraps the UIViewController
    presentViewController:animated:completion: entry point so the runtime
    "BAT" key-gate controller is never shown.
    """
    src = os.path.join(HERE, "auth", "KRYVOXAuth.dylib")
    if not os.path.isfile(src):
        raise SystemExit("missing kryvox/auth/KRYVOXAuth.dylib — build kvx-auth first")
    dst = os.path.join(APP, "KRYVOXAuth.dylib")
    shutil.copy2(src, dst)
    res = inject.add_dylib(os.path.join(APP, "Roblox"))
    report_lines.append(
        f"  key-gate bypass: KRYVOXAuth.dylib {os.path.getsize(dst):,} bytes; "
        f"LC_LOAD_DYLIB {'added' if res['added'] else 'already present'} "
        f"({res['cmd_size']} B, slack left {res.get('slack_after', 0)} B)"
    )


# ---------------------------------------------------------------- pack

EXEC_NAMES = {"Roblox", "libgloop.dylib", "Reaper", "Persona2", "RobloxLib",
              "KRYVOXAuth.dylib"}


def pack_ipa(out_path: str, report_lines: list[str]):
    files = []
    for root, _dirs, names in os.walk(APP):
        for n in names:
            full = os.path.join(root, n)
            rel = os.path.relpath(full, BUILD)
            files.append(rel)
    files.sort()

    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for rel in files:
            full = os.path.join(BUILD, rel)
            arc = "Payload/" + rel.replace(os.sep, "/")
            is_exec = (
                os.path.basename(rel) in EXEC_NAMES
                or "/Frameworks/" in arc.replace(os.sep, "/")
                or "/PlugIns/" in arc.replace(os.sep, "/")
            )
            zi = zipfile.ZipInfo.from_file(full, arc)
            zi.compress_type = zipfile.ZIP_DEFLATED
            zi.external_attr = ((0o755 if is_exec else 0o644) << 16)
            with open(full, "rb") as f:
                z.writestr(zi, f.read(), compresslevel=6)

    size = os.path.getsize(out_path)
    report_lines.append(f"  ipa: {os.path.relpath(out_path, ROOT)}  {size:,} bytes")
    report_lines.append(f"  ipa sha256: {sha256_file(out_path)}")


# ---------------------------------------------------------------- main

def main():
    global REPORT
    REPORT = []
    for d in (BUILD, DIST):
        os.makedirs(d, exist_ok=True)

    if os.path.isdir(APP):
        shutil.rmtree(APP)
    log("[1/7] copy payload")
    shutil.copytree(SRC_APP, APP)
    log(f"  {sum(len(f) for _, _, f in os.walk(APP)):,} files staged")

    log("[2/7] strip")
    strip_tree(REPORT)

    log("[3/7] plist")
    rewrite_plist(REPORT)

    log("[4/7] icons")
    install_icons(REPORT)

    log("[5/7] menu atlas")
    atlas_out = os.path.join(APP, "gloop", "dlt.zip")
    tmp_atlas = os.path.join(BUILD, "_dlt.zip")
    build_menu_atlas(tmp_atlas, REPORT)
    shutil.move(tmp_atlas, atlas_out)
    REPORT.append(f"  dlt.zip sha256: {sha256_file(atlas_out)}")

    log("[6/7] key gate")
    install_key_bypass(REPORT)

    log("[7/7] pack ipa")
    version = "2.748.1526"
    with open(os.path.join(APP, "Info.plist"), "rb") as f:
        pl = plistlib.load(f)
        version = pl.get("CFBundleShortVersionString", version)
    out_ipa = os.path.join(DIST, f"KRYVOX-{version}.ipa")
    pack_ipa(out_ipa, REPORT)

    # ship the hub script alongside
    hub_src = os.path.join(HERE, "hub", "KRYVOX_Hub.lua")
    if os.path.isfile(hub_src):
        shutil.copy2(hub_src, os.path.join(DIST, "KRYVOX_Hub.lua"))
        REPORT.append(f"  hub script sha256: {sha256_file(hub_src)}")

    with open(os.path.join(DIST, "build-report.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(REPORT) + "\n")
    log("")
    log("\n".join(REPORT))


if __name__ == "__main__":
    main()
