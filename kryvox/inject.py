"""kryvox.inject — inject / inspect / strip the KRYVOXAuth LC_LOAD_DYLIB entry.

The 2.748 main binary has header slack between the end of its load commands
and the first __TEXT section offset, so a new LC_LOAD_DYLIB can be written
without moving a single byte of code or data.

  add_dylib(path, name)      append the LC in that slack (idempotent)
  strip_dylib(data, name)    rebuild the original image for audit comparison
  describe(path)             dump load-command summary (used in build report)

Install name used:  @executable_path/KRYVOXAuth.dylib
"""
from __future__ import annotations

import struct
import sys

MH_MAGIC_64 = 0xFEEDFACF
LC_SEGMENT_64 = 0x19
LC_LOAD_DYLIB = 0x0C
LC_ID_DYLIB = 0x0D
LC_LOAD_WEAK_DYLIB = 0x80000018

DYLIB_NAME = "@executable_path/KRYVOXAuth.dylib"


def _hdr(d: bytes):
    magic, cputype, cpusub, filetype, ncmds, sizeofcmds, flags, _res = \
        struct.unpack_from("<IIIIIIII", d, 0)
    if magic != MH_MAGIC_64:
        raise ValueError(f"not a thin 64-bit Mach-O: {magic:#x}")
    return {"cputype": cputype, "filetype": filetype, "ncmds": ncmds,
            "sizeofcmds": sizeofcmds, "flags": flags}


def _commands(d: bytes):
    """Yield (offset, cmd, cmdsize, name_or_None)."""
    h = _hdr(d)
    off = 32
    for _ in range(h["ncmds"]):
        cmd, cs = struct.unpack_from("<II", d, off)
        name = None
        if cmd in (LC_LOAD_DYLIB, LC_ID_DYLIB, LC_LOAD_WEAK_DYLIB) and cs >= 24:
            no = struct.unpack_from("<I", d, off + 8)[0]
            raw = d[off + no:off + cs]
            name = raw.split(b"\x00", 1)[0].decode("utf-8", "replace")
        yield off, cmd, cs, name
        off += cs
    if off != 32 + h["sizeofcmds"]:
        raise ValueError(f"load command walk ended at {off}, header says {32 + h['sizeofcmds']}")


def _text_min_section_offset(d: bytes) -> int:
    for off, cmd, cs, _name in _commands(d):
        if cmd != LC_SEGMENT_64:
            continue
        seg = d[off + 8:off + 24].split(b"\x00", 1)[0].decode("ascii", "replace")
        if seg != "__TEXT":
            continue
        nsects = struct.unpack_from("<I", d, off + 64)[0]
        so = off + 72
        best = None
        for _ in range(nsects):
            offset = struct.unpack_from("<I", d, so + 48)[0]
            size = struct.unpack_from("<Q", d, so + 40)[0]
            if size and offset:
                if best is None or offset < best:
                    best = offset
            so += 80
        return best if best is not None else 0x4000
    raise ValueError("no __TEXT segment")


def has_dylib(d: bytes, name: str = DYLIB_NAME) -> bool:
    return any(cmd == LC_LOAD_DYLIB and nm == name for _o, cmd, _cs, nm in _commands(d))


def _pack_cmd(name: str) -> bytes:
    raw = name.encode("utf-8") + b"\x00"
    cs = (24 + len(raw) + 7) & ~7
    body = struct.pack("<IIIIII", LC_LOAD_DYLIB, cs, 24, 2, 0x00010000, 0x00010000)
    return body + raw + b"\x00" * (cs - 24 - len(raw))


def add_dylib(path: str, name: str = DYLIB_NAME) -> dict:
    """Append LC_LOAD_DYLIB into the header slack. Returns a report dict."""
    with open(path, "rb") as f:
        d = bytearray(f.read())
    h = _hdr(bytes(d))
    if has_dylib(bytes(d), name):
        return {"added": False, "already": True, "ncmds": h["ncmds"], "cmd_size": 0}
    end = 32 + h["sizeofcmds"]
    first_section = _text_min_section_offset(bytes(d))
    slack = first_section - end
    cmd = _pack_cmd(name)
    if slack < len(cmd):
        raise ValueError(f"header slack {slack} < command size {len(cmd)}")
    d[end:end + len(cmd)] = cmd
    struct.pack_into("<I", d, 16, h["ncmds"] + 1)
    struct.pack_into("<I", d, 20, h["sizeofcmds"] + len(cmd))
    with open(path, "wb") as f:
        f.write(d)
    return {"added": True, "already": False, "ncmds": h["ncmds"] + 1,
            "cmd_size": len(cmd), "slack_before": slack,
            "slack_after": slack - len(cmd)}


def strip_dylib(d: bytes, name: str = DYLIB_NAME) -> bytes:
    """Return the image as it was before add_dylib (for hash comparison)."""
    h = _hdr(d)
    cmds = list(_commands(d))
    hit = [c for c in cmds if c[1] == LC_LOAD_DYLIB and c[3] == name]
    if len(hit) != 1:
        raise ValueError(f"expected exactly one LC_LOAD_DYLIB {name}, found {len(hit)}")
    off, _cmd, cs, _nm = hit[0]
    out = bytearray(d)
    out[off:off + cs] = b"\x00" * cs          # header slack was zero-filled upstream
    struct.pack_into("<I", out, 16, h["ncmds"] - 1)
    struct.pack_into("<I", out, 20, h["sizeofcmds"] - cs)
    return bytes(out)


def describe(path: str) -> list[str]:
    with open(path, "rb") as f:
        d = f.read()
    h = _hdr(d)
    lines = [f"{path}: ncmds={h['ncmds']} sizeofcmds={h['sizeofcmds']} "
             f"header_end={32 + h['sizeofcmds']:#x} first_section={_text_min_section_offset(d):#x}"]
    for off, cmd, cs, nm in _commands(d):
        if cmd in (LC_LOAD_DYLIB, LC_ID_DYLIB, LC_LOAD_WEAK_DYLIB):
            tag = {LC_LOAD_DYLIB: "LOAD", LC_ID_DYLIB: "ID", LC_LOAD_WEAK_DYLIB: "WEAK"}[cmd]
            lines.append(f"  {tag} {nm}  (cmd {cs} bytes @ {off:#x})")
    return lines


if __name__ == "__main__":
    for p in sys.argv[1:]:
        print("\n".join(describe(p)))
