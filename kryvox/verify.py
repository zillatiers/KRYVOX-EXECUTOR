"""kryvox.verify — post-build audit of dist/KRYVOX-*.ipa.

Checks (all read-only):
  1. archive root shape is Payload/<App>/...
  2. Info.plist decodes and carries the KRYVOX identity
  3. main binary is byte-identical to the 2.748 source payload
  4. dlt.zip inside the IPA is a valid zip with the same entry names
  5. app icon override is the generated 120 px plate
  6. no _CodeSignature / SC_Info residue anywhere
  7. every Mach-O still parses (magic + header)
"""
from __future__ import annotations

import hashlib
import io
import os
import plistlib
import struct
import sys
import zipfile

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "delta-strip"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from macho import MachO  # noqa: E402
import inject  # noqa: E402

DIST = os.path.join(ROOT, "dist")
SRC_APP = os.path.join(ROOT, "delta-2748", "Payload", "Roblox.app")

PASS, FAIL = "ok  ", "FAIL"


def sha(b):
    return hashlib.sha256(b).hexdigest()


def main():
    ipas = sorted(f for f in os.listdir(DIST) if f.endswith(".ipa"))
    if not ipas:
        print("no ipa in dist/")
        return 1
    ipa = os.path.join(DIST, ipas[-1])
    print(f"auditing {ipa}")
    print(f"size     {os.path.getsize(ipa):,} bytes")
    print(f"sha256   {sha(open(ipa, 'rb').read())}")
    print()

    failures = 0

    def check(label, cond, detail=""):
        nonlocal failures
        print(f"  [{PASS if cond else FAIL}] {label}" + (f"  — {detail}" if detail else ""))
        if not cond:
            failures += 1

    with zipfile.ZipFile(ipa) as z:
        names = z.namelist()
        roots = {n.split("/")[0] for n in names}
        check("archive root is Payload/", roots == {"Payload"}, f"roots={sorted(roots)}")

        app_prefix = "Payload/KRYVOX.app/"
        check("payload path", any(n.startswith(app_prefix) for n in names))

        pl = plistlib.loads(z.read(app_prefix + "Info.plist"))
        check("CFBundleIdentifier", pl.get("CFBundleIdentifier") == "gg.kryvox.mobile",
              pl.get("CFBundleIdentifier"))
        check("CFBundleDisplayName", pl.get("CFBundleDisplayName") == "KRYVOX",
              pl.get("CFBundleDisplayName"))
        check("CFBundleName", pl.get("CFBundleName") == "KRYVOX", pl.get("CFBundleName"))
        check("UIDeviceFamily includes iPad",
              2 in (pl.get("UIDeviceFamily") or []), str(pl.get("UIDeviceFamily")))
        check("executable name", pl.get("CFBundleExecutable") == "Roblox")

        # 2b. every appex must be prefixed by the host bundle id, or iOS
        #     installs the container and then fails extension validation
        host = pl.get("CFBundleIdentifier", "")
        appex = [n for n in names if n.endswith(".appex/Info.plist")]
        bad = []
        for n in appex:
            ext_pl = plistlib.loads(z.read(n))
            ext_id = ext_pl.get("CFBundleIdentifier", "")
            if not ext_id.startswith(host + "."):
                bad.append(f"{n.split('/')[-2]}={ext_id}")
        check(f"appex ids prefixed by host ({len(appex)} found)", not bad, ", ".join(bad))

        # 2c. the pre-2.748 license-patch leftovers must not survive
        banned = ["libswiftIU", "Facetune", "SignedByEsign", "CydiaSubstrate", "Substrate"]
        hits = [f"{k}:{sum(k.lower() in n.lower() for n in names)}" for k in banned]
        check("no license-patch residue", all(h.endswith(":0") for h in hits), " ".join(hits))

        # 3. main binary integrity vs source payload, allowing exactly the
        #    one LC_LOAD_DYLIB we inject for the key-gate neutralizer
        src_bin = open(os.path.join(SRC_APP, "Roblox"), "rb").read()
        out_bin = z.read(app_prefix + "Roblox")
        try:
            injected = inject.has_dylib(out_bin)
            rebuilt = inject.strip_dylib(out_bin) if injected else b""
            exact = sha(rebuilt) == sha(src_bin)
        except Exception as e:
            injected, exact = False, False
            print(f"        inject parse error: {e}")
        check("main binary = source + LC_LOAD_DYLIB(KRYVOXAuth)", injected and exact,
              f"{sha(out_bin)[:16]}… / {len(out_bin) - len(src_bin):+d} bytes")

        # 3b. the neutralizer dylib itself must ship, be a thin arm64 dylib,
        #     carry our install name, and have a constructor to run
        auth_name = app_prefix + "KRYVOXAuth.dylib"
        auth_ok = False
        detail = "missing"
        if auth_name in names:
            ad = z.read(auth_name)
            try:
                ah = inject._hdr(ad)
                cmds = list(inject._commands(ad))
                id_name = next((nm for _o, c, _s, nm in cmds
                                if c == inject.LC_ID_DYLIB), "")
                has_init = any(c == inject.LC_SEGMENT_64
                               and (b"__mod_init_func" in ad[o:o + cs]
                                    or b"__init_offsets" in ad[o:o + cs])
                               for o, c, cs, _n in cmds)
                auth_ok = (ah["filetype"] == 6 and ah["cputype"] == 0x0100000C
                           and id_name == inject.DYLIB_NAME and has_init)
                detail = f"filetype={ah['filetype']} id={id_name} init={has_init}"
            except Exception as e:
                detail = f"parse error: {e}"
        check("key-gate neutralizer dylib valid", auth_ok, detail)

        # 4. dlt.zip validity
        atlas = z.read(app_prefix + "gloop/dlt.zip")
        with zipfile.ZipFile(io.BytesIO(atlas)) as az:
            anames = set(i.filename for i in az.infolist())
            src_atlas = zipfile.ZipFile(os.path.join(SRC_APP, "gloop", "dlt.zip"))
            snames = set(i.filename for i in src_atlas.infolist())
            check("dlt.zip entry names preserved", anames == snames,
                  f"{len(anames)} vs {len(snames)}")
            logo = Image.open(io.BytesIO(az.read("logo.png")))
            check("brand logo replaced", logo.size == (600, 600), str(logo.size))
            exec_png = Image.open(io.BytesIO(az.read("Execute.png")))
            px = exec_png.convert("RGBA").split()[3].getbbox()
            check("execute glyph non-empty", px is not None)

        # 5. icon
        icon = Image.open(io.BytesIO(z.read(app_prefix + "AppIcon60x60@2x.png")))
        check("icon 120x120", icon.size == (120, 120), str(icon.size))
        ipad_icon = Image.open(io.BytesIO(z.read(app_prefix + "AppIcon76x76@2x~ipad.png")))
        check("ipad icon 152x152", ipad_icon.size == (152, 152), str(ipad_icon.size))

        # 6. residue
        residue = [n for n in names if "_CodeSignature" in n or "/SC_Info" in n]
        check("no signing residue", not residue, ", ".join(residue[:4]))
        docs = [n for n in names if n.endswith(("README.md", "ARCHITECTURE.md"))]
        check("no upstream docs", not docs, ", ".join(docs[:4]))

        # 7. Mach-O parse pass on every binary we expect
        machos = [
            app_prefix + "Roblox",
            app_prefix + "libgloop.dylib",
            app_prefix + "KRYVOXAuth.dylib",
            app_prefix + "Frameworks/RobloxLib.framework/RobloxLib",
            app_prefix + "Frameworks/Reaper.framework/Reaper",
            app_prefix + "Frameworks/Persona2.framework/Persona2",
        ]
        tmpdir = os.path.join(ROOT, "build", "_audit")
        os.makedirs(tmpdir, exist_ok=True)
        good = 0
        for m in machos:
            if m not in names:
                continue
            p = os.path.join(tmpdir, os.path.basename(m) + ".bin")
            with open(p, "wb") as f:
                f.write(z.read(m))
            try:
                mo = MachO(p)
                if mo.ncmds > 0:
                    good += 1
            except Exception as e:
                print(f"        parse error {m}: {e}")
        check(f"mach-o binaries parse ({good}/{len(machos)})", good == len(machos))

    print()
    print("PASS" if failures == 0 else f"{failures} CHECK(S) FAILED")
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
