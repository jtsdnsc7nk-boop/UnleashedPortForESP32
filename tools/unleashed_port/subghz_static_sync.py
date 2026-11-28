#!/usr/bin/env python3
"""Update the port's *static* Sub-GHz protocols to Unleashed HEAD, where safe.

For each lib/subghz/protocols/<name>.c/.h pair:
  * skip it unless Unleashed HEAD declares `.type = SubGhzProtocolTypeStatic` (rolling-code
    protocols are left alone: their encoders are not to be upgraded on this branch);
  * search the file's Unleashed history for a version identical to the port's copy (include
    paths ignored). If found, the port never modified it, so Unleashed HEAD can replace it;
    if not, the port changed it and it is only reported.
  * new static protocols (in Unleashed, not in the port) are reported, not copied.

usage: subghz_static_sync.py <unleashed repo> <port root> [--apply]
"""
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(__file__))
from unleashed_sync import canon, INC_RE  # noqa: E402

repo, port_root = sys.argv[1], sys.argv[2]
apply = "--apply" in sys.argv
SUB = "lib/subghz/protocols"


def git(*a):
    return subprocess.run(["git", "-C", repo, *a], capture_output=True).stdout.decode("utf-8", "replace")


def read(p):
    return open(p, encoding="utf-8", errors="replace", newline="").read().replace("\r\n", "\n")


heads = sorted(p for p in git("ls-tree", "--name-only", "HEAD", SUB + "/").split() if p.endswith(".c"))
updated, port_modified, new_static, rolling = [], [], [], []
for cpath in heads:
    name = os.path.basename(cpath)[:-2]
    head_c = git("show", f"HEAD:{cpath}")
    if "SubGhzProtocolTypeStatic" not in head_c:
        rolling.append(name)
        continue
    pairs = [cpath, cpath[:-2] + ".h"]
    port_c = os.path.join(port_root, cpath)
    if not os.path.exists(port_c):
        new_static.append(name)
        continue
    ok = True
    for upath in pairs:
        pfile = os.path.join(port_root, upath)
        if not os.path.exists(pfile):
            ok = False
            break
        mine = canon(read(pfile))
        head = canon(git("show", f"HEAD:{upath}"))
        if mine == head:
            continue
        hist = git("log", "--format=%H", "--", upath).split()
        if not any(canon(git("show", f"{h}:{upath}")) == mine for h in hist):
            ok = False
            break
    if not ok:
        port_modified.append(name)
        continue
    changed = False
    for upath in pairs:
        pfile = os.path.join(port_root, upath)
        head_raw = git("show", f"HEAD:{upath}")
        if canon(read(pfile)) != canon(head_raw):
            changed = True
            if apply:
                # keep the port's include lines where it has the same header
                port_txt = read(pfile)
                port_inc = {os.path.basename(m.group(3)): m.group(0) for m in INC_RE.finditer(port_txt)}
                out = INC_RE.sub(lambda m: port_inc.get(os.path.basename(m.group(3)), m.group(0)), head_raw)
                open(pfile, "w", encoding="utf-8", newline="\n").write(out)
    if changed:
        updated.append(name)

print("updated (static, unmodified in port):", len(updated), " ".join(updated))
print("port-modified static (left alone):", len(port_modified), " ".join(port_modified))
print("new static in Unleashed (not in port):", " ".join(new_static))
print("rolling/dynamic (skipped):", len(rolling))
