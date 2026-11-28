#!/usr/bin/env python3
"""Merge Flipper IR library files (universal remote DBs).

Usage: merge_ir.py <base.ir> <extra.ir> <out.ir>

Copies <base> verbatim (signal order is kept, since the universal remote
tries signals in file order), then appends each signal of <extra> whose
normalized block (name/type/protocol/address/command or raw data) is not
already present. Comments inside appended <extra> blocks are dropped.

Used to fold the Unleashed firmware's infrared/assets/*.ir (GPLv3, from
https://github.com/DarkFlippers/unleashed-firmware) into this port's
sdcard/infrared/assets/*.ir.
"""
import sys


def parse(path):
    with open(path, encoding="utf-8") as f:
        lines = [l.rstrip("\r\n") for l in f]
    header, blocks, cur = [], [], None
    for line in lines:
        if line.startswith("name:"):
            cur = [line]
            blocks.append(cur)
        elif cur is None:
            if not line.startswith("#"):
                header.append(line)
        elif line.startswith("#") or not line.strip():
            continue
        else:
            cur.append(line)
    return header, blocks


def key(block):
    norm = []
    for line in block:
        k, _, v = line.partition(":")
        norm.append((k.strip().lower(), " ".join(v.split()).upper()))
    return tuple(norm)


def main():
    base, extra, out = sys.argv[1:4]
    header, base_blocks = parse(base)
    _, extra_blocks = parse(extra)
    seen = {key(b) for b in base_blocks}
    merged = list(base_blocks)
    added = 0
    for b in extra_blocks:
        k = key(b)
        if k not in seen:
            seen.add(k)
            merged.append(b)
            added += 1
    with open(base, encoding="utf-8") as f:
        base_text = f.read().replace("\r\n", "\n")
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write(base_text if base_text.endswith("\n") else base_text + "\n")
        if added:
            f.write("#\n# ---- Added from Unleashed firmware (GPLv3) ----\n")
            for b in merged[len(base_blocks):]:
                f.write("#\n" + "\n".join(b) + "\n")
    print(f"{out}: base={len(base_blocks)} extra={len(extra_blocks)} added={added} total={len(merged)}")


if __name__ == "__main__":
    main()
