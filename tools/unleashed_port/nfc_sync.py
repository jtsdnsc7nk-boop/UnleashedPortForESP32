#!/usr/bin/env python3
"""Three-way sync of Unleashed's lib/nfc (or an app directory) into this port.

The port keeps Unleashed/OFW code but rewrites include paths for ESP-IDF components
(e.g. <nfc/protocols/x.h> -> <protocols/x.h>). This tool:

  1. normalises include paths on all three sides (base, port, Unleashed) so that the
     path rewrite never shows up as a change;
  2. finds the Unleashed commit that matches the port best (the base);
  3. per file: takes Unleashed's version when the port never changed it, keeps the port's
     when Unleashed never changed it, and runs `git merge-file` (diff3) when both did;
  4. writes results back in the port's include style.

usage:
  nfc_sync.py base   <unleashed repo> <unl subdir> <port dir> <candidate commit>...
  nfc_sync.py merge  <unleashed repo> <unl subdir> <port dir> <base commit> [--dry-run]

Conflicted files keep diff3 conflict markers and are listed at the end.
"""
import os
import re
import subprocess
import sys
import tempfile

# Unleashed include prefix -> port include prefix. Applied to #include lines only.
INCLUDE_RULES = [
    (r"<nfc/protocols/", "<protocols/"),
    (r"<nfc/helpers/", "<helpers/"),
    (r"<mbedtls/include/mbedtls/", "<mbedtls/"),
    (r"<lib/toolbox/", "<toolbox/"),
    (r"<lib/nfc/protocols/", "<protocols/"),
    (r"<lib/nfc/helpers/", "<helpers/"),
    (r"<lib/nfc/nfc.h>", "<nfc.h>"),
    (r"<lib/bit_lib/", "<bit_lib/"),
    (r"<bit_lib/bit_lib.h>", "<bit_lib.h>"),
    (r"<lib/flipper_format/", "<flipper_format/"),
]
INCLUDE_RE = re.compile(r"^(\s*#\s*include\s+)(.*)$", re.M)


def to_port(text):
    def fix(m):
        inc = m.group(2)
        for a, b in INCLUDE_RULES:
            inc = inc.replace(a, b)
        return m.group(1) + inc
    return INCLUDE_RE.sub(fix, text)


def git(repo, *args, binary=False):
    r = subprocess.run(["git", "-C", repo, *args], capture_output=True)
    return r.stdout if binary else r.stdout.decode("utf-8", "replace")


def tree(repo, commit, subdir):
    out = git(repo, "ls-tree", "-r", "--name-only", commit, subdir + "/")
    return [p[len(subdir) + 1:] for p in out.splitlines()]


def show(repo, commit, path):
    return git(repo, "show", f"{commit}:{path}", binary=True).decode("utf-8", "replace")


def src_files(port_dir):
    out = []
    for root, _, files in os.walk(port_dir):
        for f in files:
            if f.endswith((".c", ".h", ".cpp")):
                out.append(os.path.relpath(os.path.join(root, f), port_dir).replace("\\", "/"))
    return sorted(out)


def read(p):
    with open(p, encoding="utf-8", errors="replace", newline="") as fh:
        return fh.read().replace("\r\n", "\n")


def cmd_base(repo, subdir, port_dir, commits):
    port = {p: to_port(read(os.path.join(port_dir, p))) for p in src_files(port_dir)}
    for c in commits:
        files = set(tree(repo, c, subdir))
        same = sum(1 for p, t in port.items()
                   if p in files and to_port(show(repo, c, f"{subdir}/{p}")) == t)
        info = git(repo, "log", "-1", "--format=%cs %s", c).strip()
        print(f"{same}/{len(port)} {c[:10]} {info}", flush=True)


def cmd_merge(repo, subdir, port_dir, base, dry):
    head = "HEAD"
    unl_files = [p for p in tree(repo, head, subdir) if p.endswith((".c", ".h", ".cpp"))]
    base_files = set(tree(repo, base, subdir))
    port_files = set(src_files(port_dir))
    stats = {"take_unl": [], "keep_port": [], "same": [], "merged": [], "conflict": [],
             "new": [], "port_only": sorted(port_files - set(unl_files))}
    for p in unl_files:
        theirs = to_port(show(repo, head, f"{subdir}/{p}"))
        dst = os.path.join(port_dir, p)
        if p not in port_files:
            stats["new"].append(p)
            out = theirs
        else:
            ours = to_port(read(dst))
            b = to_port(show(repo, base, f"{subdir}/{p}")) if p in base_files else None
            if ours == theirs:
                stats["same"].append(p)
                continue
            if b is not None and ours == b:
                stats["take_unl"].append(p)
                out = theirs
            elif b is not None and theirs == b:
                stats["keep_port"].append(p)
                continue
            else:
                with tempfile.TemporaryDirectory() as td:
                    fo, fb, ft = (os.path.join(td, n) for n in ("ours", "base", "theirs"))
                    for fn, txt in ((fo, ours), (fb, b or ""), (ft, theirs)):
                        with open(fn, "w", encoding="utf-8", newline="\n") as fh:
                            fh.write(txt)
                    r = subprocess.run(["git", "merge-file", "--diff3", "-L", "port",
                                        "-L", "base", "-L", "unleashed", fo, fb, ft])
                    out = read(fo)
                    (stats["conflict"] if r.returncode else stats["merged"]).append(p)
        if not dry:
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            with open(dst, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(out)
    for k, v in stats.items():
        print(f"{k}: {len(v)}")
        if k in ("conflict", "new", "port_only", "merged"):
            for p in v:
                print("   ", p)


if __name__ == "__main__":
    mode, repo, subdir, port_dir = sys.argv[1:5]
    if mode == "base":
        cmd_base(repo, subdir, port_dir, sys.argv[5:])
    else:
        cmd_merge(repo, subdir, port_dir, sys.argv[5], "--dry-run" in sys.argv)
