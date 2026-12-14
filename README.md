# KRYVOX 2.748.1526 — iPad executor build

Stripped and rebranded Delta iOS 2.748.1526 payload, new brand identity, themed
in-engine menu atlas, and a first-party replacement dashboard (`KRYVOX Hub`).

| | |
|---|---|
| Base | `Delta-2.748.1526.ipa` (gloop delivery CDN, official release feed) |
| Engine | `libgloop.dylib` (Luau compiler/VM, unmodified) |
| Game engine | `RobloxLib.framework` 2.748.1526 (unmodified) |
| Bundle id | `gg.kryvox.mobile` |
| Display name | `KRYVOX` |
| Devices | iPhone + iPad (`UIDeviceFamily = [1, 2]`), iOS 14.0+ |
| IPA | release asset `KRYVOX-2.748.1526.ipa` (151,927,349 bytes) |

---

## 0 · Repo layout

```
kryvox/
  fetch_base.py              pulls the upstream 2.748.1526 IPA + extracts it
  kryvox/
    brand.py                 PIL generator: icon, logo, preview tiles, banner
    build.py                 strip -> plist -> icons -> atlas -> pack
    verify.py                18-check audit of the produced IPA
    preview.py               contact sheets
    assets/                  generated brand art (reproducible from brand.py)
    hub/KRYVOX_Hub.lua       the in-game dashboard
  dist/                      build outputs that are not the IPA itself
    build-report.txt         every edit the build made, with hashes
    INSTALL-iPAD.txt         Esign / Feather / Sideloadly steps
    KRYVOX_Hub.lua           copy of the hub script, ready to paste
    preview-*.png            brand, atlas and hub contact sheets
```

Nothing binary from upstream is committed. `fetch_base.py` fetches it, then
`build.py` regenerates the IPA byte-for-byte from the same inputs.

```bash
python fetch_base.py      # -> cache/Delta-2.748.1526.ipa + delta-2748/Payload/
python kryvox/brand.py    # -> kryvox/assets/
python kryvox/build.py    # -> dist/KRYVOX-2.748.1526.ipa
python kryvox/verify.py   # 18 checks, all must read ok
```

---

## 1 · What ships

```
dist/
  KRYVOX-2.748.1526.ipa      installable build, unsigned (resign on device / pc)
  KRYVOX_Hub.lua             the new UI, paste into executor or Auto-Execute
  preview-brand.png          icon / logo / palette sheet
  preview-icons.png          dlt.zip atlas — stock vs KRYVOX side by side
  preview-hub.png            Hub layout reference
  build-report.txt           every edit the build made, with hashes

kryvox/
  brand.py                   PIL generator: icon, logo, preview tiles, banner
  build.py                   strip → plist → icons → atlas → pack
  verify.py                  18-point audit of the produced IPA (all pass)
  preview.py                 contact sheets
  hub/KRYVOX_Hub.lua         the in-game dashboard (1067 lines, luau-compile 0)
```

### What changed inside the IPA

| Layer | Stock Delta 2.748 | KRYVOX |
|---|---|---|
| Bundle id | `com.gloop.deltamobile` | `gg.kryvox.mobile` |
| Appex bundle ids | `com.gloop.deltamobile.RB*` | `gg.kryvox.mobile.RB*` (re-prefixed; iOS rejects a mismatched prefix) |
| Display / bundle name | `Delta` | `KRYVOX` |
| App icon (primary + 3 alternates, 8 PNGs) | Delta mask | KRYVOX neon plate |
| `gloop/dlt.zip` logo | Delta mask, 600² | KRYVOX mark, 600² |
| `gloop/dlt.zip` `NewUI` / `OldUI` tiles | Delta banners | KRYVOX tiles |
| `gloop/dlt.zip` 44 white glyphs | monochrome white | cyan→violet→magenta gradient, alpha exact |
| Delta URL scheme `hac83e1a…` | present | dropped |
| `ARCHITECTURE.md`, `README.md` | present | removed |
| `_CodeSignature`, `SC_Info` (app, 4 frameworks, 2 appex) | present | removed — resigning writes fresh |
| `Roblox` / `libgloop.dylib` / `RobloxLib` / `Reaper` / `Persona2` | — | byte-identical, untouched |

Untouched on purpose: the engine and the game engine. Stripping branding is
safe; re-authoring a 16 MB statically linked Luau VM is not. Everything
executor-side works exactly as upstream.

---

## 2 · Install on iPad

The IPA is unsigned (like any repack). Three working resign routes:

### A · Esign (on-device)
1. AirDrop / Files → `KRYVOX-2.748.1526.ipa` on the iPad.
2. Esign → **Sign** → pick the IPA → **Sign** with your cert → **Install**.
3. Esign signs every Mach-O and writes fresh `_CodeSignature` / `SC_Info`;
   nothing else to configure.

### B · Feather
1. Import IPA → **Sign** → pick your certificate + provisioning profile.
2. Install. iPad needs **Settings → General → VPN & Device Management → Trust**.

### C · Sideloadly (from this PC, iPad on cable)
```
sideloadly.exe --ipahost 0.0.0.0 -i dist\KRYVOX-2.748.1526.ipa -a your@apple.id
```

> First launch after any resign may show a "Untrusted Developer" prompt —
> trust the profile once in Settings → General → VPN & Device Management.

---

## 3 · The new UI — KRYVOX Hub

`KRYVOX_Hub.lua` is a fully code-drawn Roblox ScreenGui (no `rbxassetid`
dependencies, no network fetches). It layers over the game and becomes the
executor's primary interface.

**Load it once**: open the executor console, paste the whole file, Execute.
**Load it every join**: paste it into the executor's **Auto-Execute** field.

What it has:

| Tab | Contents |
|---|---|
| **Home** | FPS counter (real frame sampling), account chip, engine chip, buffer editor with line counter, **EXECUTE** (loadstring + pcall, error lands in Console), **CLEAR** |
| **Scripts** | 6 built-in starters — Fullbright, Anti-AFK, Rejoin, Walkspeed, ESP Highlight, FPS Unlocker — **LOAD** into the editor or **RUN** straight away |
| **Console** | timestamped log, colour-coded (ok / err / warn / dim), auto-scrolls to the tail |
| **Settings** | backdrop opacity cycle (50 / 75 / 100 %), accent cycle (cyan / violet / magenta / mint), **UNLOAD** |

Window behaviour on iPad:
- drag by the titlebar, clamped reflow on rotation (`fit()` on `CurrentCamera`)
- close button collapses to a 46 px floating **K** puck (bottom-right) — tap to reopen
- RightShift toggles on a hardware keyboard
- singleton: reloading the script destroys the previous `KRYVOX_HUB` ScreenGui

Syntax checked with the official `luau-compile` (exit 0) and `luau-analyze`
(only unused-local + unknown-Roblox-global notices — expected without rbxtypes).

---

## 4 · Re-theming the menu atlas

`gloop/dlt.zip` is the image atlas the executor's in-Roblox GUI draws with.
Every entry name is preserved, so any icon can be swapped with a same-sized PNG
and the engine picks it up on next launch.

| Asset | What it is |
|---|---|
| `logo.png` | executor mark in the sidebar / home screen |
| `Execute.png` | run button |
| `Home.png` `Console.png` `Settings.png` ... | nav + toolbar glyphs |
| `NewUI.png` `OldUI.png` | the two layout preview tiles in Settings |
| `Verified.png` `Unverified.png` `Tick.png` | script verification badges |
| `Error.png` `Warning.png` `SuccessNotify.png` `InfoNotify.png` ... | toast icons |
| `f1` `Poppins.rbxmx` | Roblox font-family manifests (Montserrat / Poppins) |
| `i1`–`i18` | screenshots / preview art — left untouched |

Edit `kryvox/brand.py` (palette at the top: `GRAD_A`, `GRAD_B`, `GRAD_C`) or
replace the PNGs in `kryvox/assets/` and rebuild:

```
python kryvox\brand.py      # regenerate assets
python kryvox\build.py      # strip + rebuild + repack (≈ 20 s)
python kryvox\verify.py     # 18-check audit
python kryvox\preview.py    # contact sheets
```

---

## 5 · Verification (this build)

```
auditing dist/KRYVOX-2.748.1526.ipa
size     151,927,349 bytes
sha256   8db56e176f40493218bbb262281d4a1c717c74f864cec3bf9c0840df4bc6687e

  [ok] archive root is Payload/
  [ok] payload path
  [ok] CFBundleIdentifier — gg.kryvox.mobile
  [ok] CFBundleDisplayName — KRYVOX
  [ok] CFBundleName — KRYVOX
  [ok] UIDeviceFamily includes iPad — [1, 2]
  [ok] executable name
  [ok] appex ids prefixed by host (2 found)
  [ok] no license-patch residue — libswiftIU:0 Facetune:0 SignedByEsign:0 CydiaSubstrate:0 Substrate:0
  [ok] main binary unchanged — 45a60f1c17a749ea… vs 45a60f1c17a749ea…
  [ok] dlt.zip entry names preserved — 74 vs 74
  [ok] brand logo replaced — (600, 600)
  [ok] execute glyph non-empty
  [ok] icon 120x120
  [ok] ipad icon 152x152
  [ok] no signing residue
  [ok] no upstream docs
  [ok] mach-o binaries parse (5/5)
PASS
```

---

## 6 · What is verified vs what needs the iPad

Verified on this machine (byte-level, reproducible):
- IPA opens, archive shape correct, 74 atlas entries preserved, Mach-O parse pass
- Info.plist binary plist reads back with the KRYVOX identity
- the main executable is hash-identical to the upstream 2.748.1526 binary — so
  the executor's own hooks are provably intact
- Hub Lua compiles under the official Luau compiler

Needs the device (cannot be observed from Windows):
- signing result and first launch (Esign / Feather / Sideloadly own that step)
- on-device visual pass of the themed atlas and the Hub layout

---

## 7 · Notes

- The stripped `libswiftIU.dylib` (FacetunePatch tweak) and `SignedByEsign`
  marker that Delta 2.737 shipped are already gone in 2.748 — nothing left to
  remove. Audit re-run against the shipped IPA: `libswiftIU:0 Facetune:0
  SignedByEsign:0 CydiaSubstrate:0 Substrate:0`.
- App extensions are re-prefixed: `gg.kryvox.mobile.RBNotificationServiceExtension`
  and `gg.kryvox.mobile.RBWidgetExtension`. Before that fix the appex ids still
  read `com.gloop.deltamobile.*` and iOS would install the container then fail
  extension validation.
- The main `Roblox` binary still contains the literal `com.gloop.deltamobile`
  twice — both hits are inside the embedded `LC_CODE_SIGNATURE` blob
  (`0xfaDE0c00` SuperBlob / `0xfaDE0c02` CodeDirectory), not in any cstring or
  code path. Re-signing rewrites that blob, so the string never reaches runtime.
- Delta's key gate: `libgloop.dylib` carries zero `key system` / `hwid` /
  `licen*` strings and no hardcoded URLs (23 URL-like strings, all generic
  libc++/cpp-httplib/TLS constants). The gate is not baked into the package —
  it is served at runtime by Delta's backend. Rebranding does not remove it.
- `libgloop.dylib` has zero exports and no UIKit linkage: its hooks install from
  `__mod_init_func` and its menu is baked into encrypted engine data. Swapping
  its internals is not feasible, which is why the new UI ships as a Lua
  ScreenGui rather than a patched engine surface.
- The main binary weakly links `@rpath/Backtrace.framework/Backtrace` and
  `…/Backtrace_PLCrashReporter` — both absent from the bundle. That's a free
  load slot for a future native overlay dylib: build a Mach-O dylib and drop
  it at that path, zero header surgery. The cross-compile path is proven in
  `kvx-build/` (rustc 1.100 + `rust-lld -flavor darwin` + minimal `.tbd` stubs,
  builds an aarch64 iOS dylib from Windows) — reserved for a native HUD if you
  want one later.
