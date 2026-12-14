# NOTICE

KRYVOX is a repack of the upstream Delta iOS payload `2.748.1526`.

- No upstream binary is redistributed in this repository. `fetch_base.py`
  downloads it from the vendor's own release feed at build time.
- `Roblox`, `libgloop.dylib`, `RobloxLib.framework`, `Reaper.framework` and
  `Persona2.framework` are shipped byte-identical to upstream. The build only
  changes package metadata, icons, and the `gloop/dlt.zip` image atlas.
- Roblox, RobloxLib, Persona2 and the Delta engine remain the property of their
  respective owners. This repository contains none of them — only the tooling
  that rewrites a copy you fetch yourself.
- The brand art under `kryvox/assets/` and the `kryvox/hub/KRYVOX_Hub.lua`
  dashboard are original to this project.

Use it on hardware you own, with a signing identity you control.
