#!/usr/bin/env python3
"""Build the Windows installer .exe (k0zer0 Unleashed Installer) for a release.

usage: py -3.13 tools/installer/build_installer.py [parts.zip] [out dir]
       (defaults: newest dist/*-parts.zip, dist)

Creates a build venv in out/installer_venv (outside the repo) with esptool, pyserial
and PyInstaller, bundles the parts.zip into the .exe and writes
<out dir>/unleashed-k0zer0-t_embed-<ver>-installer.exe.
"""
import glob
import os
import shutil
import subprocess
import sys
import venv

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
VENV = os.path.abspath(os.path.join(ROOT, "..", "out", "installer_venv"))
WORK = os.path.abspath(os.path.join(ROOT, "..", "out", "installer_build"))


def main():
    parts = sys.argv[1] if len(sys.argv) > 1 else None
    if not parts:
        found = sorted(glob.glob(os.path.join(ROOT, "dist", "*-parts.zip")), key=os.path.getmtime)
        if not found:
            sys.exit("no dist/*-parts.zip: run tools/unleashed_port/make_release.py first")
        parts = found[-1]
    out = os.path.abspath(sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, "dist"))
    stem = os.path.basename(parts)[: -len("-parts.zip")]

    py = os.path.join(VENV, "Scripts", "python.exe")
    if not os.path.exists(py):
        venv.create(VENV, with_pip=True)
    subprocess.run([py, "-m", "pip", "install", "-q", "--upgrade", "esptool", "pyserial",
                    "pyinstaller"], check=True)

    shutil.rmtree(WORK, ignore_errors=True)
    fw_dir = os.path.join(WORK, "firmware")
    os.makedirs(fw_dir)
    shutil.copy(parts, fw_dir)

    name = f"{stem}-installer"
    subprocess.run([
        py, "-m", "PyInstaller", "--noconfirm", "--onefile", "--windowed", "--clean",
        "--name", name,
        "--distpath", out, "--workpath", os.path.join(WORK, "build"),
        "--specpath", WORK,
        "--collect-all", "esptool",
        "--add-data", f"{fw_dir}{os.pathsep}firmware",
        "--add-data", f"{os.path.join(HERE, 'NOTICE.txt')}{os.pathsep}.",
        os.path.join(HERE, "tembed_installer.py"),
    ], check=True)
    exe = os.path.join(out, name + ".exe")
    print(f"{exe}  {os.path.getsize(exe) / 1048576:.1f} MB")


if __name__ == "__main__":
    main()
