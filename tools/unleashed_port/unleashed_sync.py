#!/usr/bin/env python3
"""Three-way sync of an Unleashed source directory into the matching directory of this port.

Generalises nfc_sync.py to directories whose include style differs from Unleashed's in ways
a fixed prefix rewrite can't express (e.g. components/gui uses "../view.h" where Unleashed
writes <gui/view.h>). Include lines are compared and merged by header *basename* only, then
written back in the port's style:

  * if the port's copy of the file already includes a header with that basename, its exact
    #include line is reused;
  * otherwise the Unleashed path is mapped with --map PREFIX=PORTDIR (a header under PORTDIR
    becomes a path relative to the file being written), or left as Unleashed wrote it.

Everything else works like nfc_sync.py: find the closest Unleashed commit ("base"), then per
file take Unleashed's version when the port never changed it, keep the port's when Unleashed
never changed it, and run `git merge-file --diff3` when both did.

usage:
  unleashed_sync.py base  <unl repo> <unl subdir> <port dir> <commit>...
  unleashed_sync.py merge <unl repo> <unl subdir> <port dir> <base> [--map gui/=components/gui ...]
                          [--only file ...] [--skip file ...] [--dry-run]
"""
import os
import re
import subprocess
import sys
import tempfile

INC_RE = re.compile(r'^([ \t]*#[ \t]*include[ \t]*)([<"])([^>"]+)([>"])(.*)$', re.M)
PORT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


def canon(text):
    """Replace every include target with its basename, so path style never differs."""
    return INC_RE.sub(lambda m: f"{m.group(1)}<@{os.path.basename(m.group(3))}@>{m.group(5)}", text)


def decanon(text, port_text, out_path, maps):
    """Turn canonical includes back into real ones, preferring the port file's own lines."""
    port_lines = {}
    for m in INC_RE.finditer(port_text or ""):
        port_lines.setdefault(os.path.basename(m.group(3)), m.group(0)[len(m.group(1)):])

    def back(m, unl_lines):
        base = m.group(3)[1:-1] if m.group(3).startswith("@") else m.group(3)
        if base in port_lines:
            return m.group(1) + port_lines[base].split("//")[0].rstrip() + m.group(5)
        orig = unl_lines.get(base)
        if orig is None:
            return m.group(1) + f"<{base}>" + m.group(5)
        path = orig
        for prefix, pdir in maps:
            if orig.startswith(prefix):
                target = os.path.join(PORT_ROOT, pdir, orig[len(prefix):])
                if os.path.exists(target) or True:
                    rel = os.path.relpath(target, os.path.dirname(out_path)).replace("\\", "/")
                    return m.group(1) + f'"{rel}"' + m.group(5)
        return m.group(1) + f"<{path}>" + m.group(5)

    return back, port_lines


def git(repo, *args):
    r = subprocess.run(["git", "-C", repo, *args], capture_output=True)
    return r.stdout.decode("utf-8", "replace")


def tree(repo, commit, subdir):
    out = git(repo, "ls-tree", "-r", "--name-only", commit, subdir + "/")
    return [p[len(subdir) + 1:] for p in out.splitlines()]


def show(repo, commit, path):
    return git(repo, "show", f"{commit}:{path}").replace("\r\n", "\n")


def read(p):
    with open(p, encoding="utf-8", errors="replace", newline="") as fh:
        return fh.read().replace("\r\n", "\n")


def src_files(d):
    out = []
    for root, _, files in os.walk(d):
        for f in files:
            if f.endswith((".c", ".h", ".cpp")):
                out.append(os.path.relpath(os.path.join(root, f), d).replace("\\", "/"))
    return sorted(out)


def cmd_base(repo, subdir, port_dir, commits):
    port = {p: canon(read(os.path.join(port_dir, p))) for p in src_files(port_dir)}
    for c in commits:
        files = set(tree(repo, c, subdir))
        same = sum(1 for p, t in port.items()
                   if p in files and canon(show(repo, c, f"{subdir}/{p}")) == t)
        print(f"{same}/{len(port)} {c[:10]} {git(repo, 'log', '-1', '--format=%cs %s', c).strip()}",
              flush=True)


def cmd_merge(repo, subdir, port_dir, base, maps, only, skip, dry):
    unl_files = [p for p in tree(repo, "HEAD", subdir) if p.endswith((".c", ".h", ".cpp"))]
    if only:
        unl_files = [p for p in unl_files if p in only]
    unl_files = [p for p in unl_files if p not in skip]
    base_files = set(tree(repo, base, subdir))
    port_files = set(src_files(port_dir))
    stats = {k: [] for k in ("take_unl", "keep_port", "same", "merged", "conflict", "new")}
    stats["port_only"] = sorted(port_files - set(tree(repo, "HEAD", subdir)))
    for p in unl_files:
        dst = os.path.join(port_dir, p)
        theirs_raw = show(repo, "HEAD", f"{subdir}/{p}")
        unl_lines = {os.path.basename(m.group(3)): m.group(3) for m in INC_RE.finditer(theirs_raw)}
        theirs = canon(theirs_raw)
        ours_raw = read(dst) if p in port_files else None
        if ours_raw is None:
            stats["new"].append(p)
            merged = theirs
        else:
            ours = canon(ours_raw)
            b = canon(show(repo, base, f"{subdir}/{p}")) if p in base_files else None
            if ours == theirs:
                stats["same"].append(p)
                continue
            if b is not None and ours == b:
                stats["take_unl"].append(p)
                merged = theirs
            elif b is not None and theirs == b:
                stats["keep_port"].append(p)
                continue
            else:
                with tempfile.TemporaryDirectory() as td:
                    fo, fb, ft = (os.path.join(td, n) for n in ("o", "b", "t"))
                    for fn, txt in ((fo, ours), (fb, b or ""), (ft, theirs)):
                        open(fn, "w", encoding="utf-8", newline="\n").write(txt)
                    r = subprocess.run(["git", "merge-file", "--diff3", "-L", "port", "-L", "base",
                                        "-L", "unleashed", fo, fb, ft])
                    merged = read(fo)
                    (stats["conflict"] if r.returncode else stats["merged"]).append(p)
        back, _ = decanon(merged, ours_raw, dst, maps)
        out = INC_RE.sub(lambda m: back(m, unl_lines), merged)
        if not dry:
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            open(dst, "w", encoding="utf-8", newline="\n").write(out)
    for k, v in stats.items():
        print(f"{k}: {len(v)}")
        if k in ("conflict", "new", "port_only", "merged"):
            for p in v:
                print("   ", p)


def main():
    mode, repo, subdir, port_dir = sys.argv[1:5]
    rest = sys.argv[5:]
    if mode == "base":
        return cmd_base(repo, subdir, port_dir, rest)
    base = rest[0]
    maps, only, skip, dry, cur = [], set(), set(), False, None
    for a in rest[1:]:
        if a in ("--map", "--only", "--skip"):
            cur = a
        elif a == "--dry-run":
            dry = True
        elif cur == "--map":
            k, v = a.split("=", 1)
            maps.append((k, v))
        elif cur == "--only":
            only.add(a)
        elif cur == "--skip":
            skip.add(a)
    cmd_merge(repo, subdir, port_dir, base, maps, only, skip, dry)


if __name__ == "__main__":
    main()
