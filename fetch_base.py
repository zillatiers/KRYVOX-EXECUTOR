"""fetch_base — pull the upstream 2.748.1526 payload the build is derived from.

Nothing binary from upstream is committed to this repo. This script fetches the
official release feed, downloads the matching IPA, extracts it, and leaves:

    delta-2748/Payload/Roblox.app/     <- input for kryvox/build.py

Run:
    python fetch_base.py

Environment:
    KRYVOX_FEED   override the release feed URL
    KRYVOX_OUT    override the extraction directory (default: delta-2748)

Note on the feed: it is a static JSON file on Cloudflare Pages, so a stale
edge cache can hand back an older version_string than the one you asked for.
The script prints what it actually got and refuses to extract anything whose
version does not start with the requested major.minor.
"""
from __future__ import annotations

import json
import os
import sys
import urllib.request
import zipfile

FEED = os.environ.get(
    "KRYVOX_FEED",
    "https://gloop-cdn.pages.dev/versions/Delta/ios.json",
)
CDN_BASE = "https://cdn.glopdelivery.com/file/"
WANT = "2.748"
OUT_DIR = os.environ.get("KRYVOX_OUT", "delta-2748")
CACHE_DIR = "cache"

UA = "kryvox-build/1.0"


def get(url: str, dest: str | None = None) -> bytes | None:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=120) as r:
        if dest is None:
            return r.read()
        total = int(r.headers.get("Content-Length") or 0)
        done = 0
        with open(dest, "wb") as f:
            while True:
                chunk = r.read(1 << 20)
                if not chunk:
                    break
                f.write(chunk)
                done += len(chunk)
                if total:
                    pct = done * 100 // total
                    sys.stdout.write(f"\r  {done:,}/{total:,} bytes  {pct}%")
                    sys.stdout.flush()
        sys.stdout.write("\n")
    return None


def main() -> int:
    print(f"feed    {FEED}")
    feed = json.loads(get(FEED))
    version = feed.get("version_string", "")
    filename = feed.get("filename", f"Delta-{version}.ipa")
    print(f"version {version}   file {filename}")

    if not version.startswith(WANT):
        print(f"feed is serving {version}, expected {WANT}.x — aborting.")
        return 1

    os.makedirs(CACHE_DIR, exist_ok=True)
    ipa = os.path.join(CACHE_DIR, filename)
    if os.path.isfile(ipa) and os.path.getsize(ipa) > (100 << 20):
        print(f"cached  {ipa} ({os.path.getsize(ipa):,} bytes)")
    else:
        url = CDN_BASE + filename
        print(f"download {url}")
        get(url, ipa)
        print(f"saved   {ipa} ({os.path.getsize(ipa):,} bytes)")

    if os.path.isdir(OUT_DIR):
        print(f"extract skipped, {OUT_DIR}/ already exists")
        return 0

    print(f"extract -> {OUT_DIR}/")
    with zipfile.ZipFile(ipa) as z:
        z.extractall(OUT_DIR)
    app = os.path.join(OUT_DIR, "Payload", "Roblox.app")
    print(f"payload {app}")
    if not os.path.isdir(app):
        print("payload layout unexpected")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
