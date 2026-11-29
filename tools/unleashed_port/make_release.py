#!/usr/bin/env python3
"""Build the install files for a T-Embed CC1101 release of k0zer0's Unleashed port.

usage: python tools/unleashed_port/make_release.py [build dir] [out dir]
       (defaults: build_t_embed, dist)

Writes to <out dir>:
  unleashed-k0zer0-t_embed-<ver>-qflipper.tgz
      qFlipper "Install from file" package. qFlipper uploads the folder inside it to
      /ext/update/<folder>/ and asks the device to update from update.fuf. On this port
      update.fuf is the ESP32 app image itself: the RPC updater validates it (ESP32-S3,
      furi_esp32 project, built for lilygo_t_embed_cc1101) and flashes it into the
      inactive OTA slot. Needs a T-Embed already running this port (or the original
      Flipper-Zero-ESP32-Port with its dual-OTA layout) and an SD card.
  unleashed-k0zer0-t_embed-<ver>-full.bin
      one image for a first install at offset 0x0 (esptool / web flashers); erases
      nothing outside the firmware partitions.
  unleashed-k0zer0-t_embed-<ver>-parts.zip
      bootloader, partition table, app and OTA data with flash_args, for esptool.
  SHA256SUMS.txt
"""
import hashlib
import io
import os
import re
import subprocess
import sys
import tarfile
import zipfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
BOARD = "lilygo_t_embed_cc1101"


def app_version(app_bin):
    # esp_app_desc_t sits after the 24-byte image header and 8-byte segment header:
    # magic(4) secure_version(4) reserv1(8) version[32]
    with open(app_bin, "rb") as f:
        head = f.read(24 + 8 + 48)
    if head[0] != 0xE9 or int.from_bytes(head[32:36], "little") != 0xABCD5432:
        sys.exit(f"{app_bin}: not an ESP32 app image")
    ver = head[48:80].split(b"\0")[0].decode()
    if not ver.endswith("+" + BOARD):
        sys.exit(f"{app_bin}: version {ver!r} is not a {BOARD} build")
    return ver.split("+")[0]


def tar_add(tar, name, data):
    info = tarfile.TarInfo(name)
    info.size = len(data)
    info.mode = 0o644
    info.mtime = 0
    tar.addfile(info, io.BytesIO(data))


def main():
    build = os.path.join(ROOT, sys.argv[1] if len(sys.argv) > 1 else "build_t_embed")
    out = os.path.join(ROOT, sys.argv[2] if len(sys.argv) > 2 else "dist")
    os.makedirs(out, exist_ok=True)

    app = os.path.join(build, "furi_esp32.bin")
    ver = app_version(app)
    stem = f"unleashed-k0zer0-t_embed-{ver}"
    app_data = open(app, "rb").read()
    outputs = []

    # 1. qFlipper package
    folder = f"unl_k0zer0_t_embed_{ver.replace('.', '_')}"
    tgz = os.path.join(out, f"{stem}-qflipper.tgz")
    with tarfile.open(tgz, "w:gz", format=tarfile.USTAR_FORMAT) as tar:
        dir_info = tarfile.TarInfo(folder)
        dir_info.type = tarfile.DIRTYPE
        dir_info.mode = 0o755
        tar.addfile(dir_info)
        tar_add(tar, f"{folder}/update.fuf", app_data)
    outputs.append(tgz)

    # 2. flash layout from the build
    flash_args = open(os.path.join(build, "flash_args"), encoding="utf-8").read().split("\n")
    options = flash_args[0].split()
    parts = []
    for line in flash_args[1:]:
        m = re.match(r"(0x[0-9a-fA-F]+)\s+(\S+)", line.strip())
        if m:
            parts.append((int(m.group(1), 16), m.group(2)))

    # 3. merged image for a first install
    full = os.path.join(out, f"{stem}-full.bin")
    cmd = [sys.executable, "-m", "esptool", "--chip", "esp32s3", "merge_bin", "-o", full, *options]
    for off, path in parts:
        cmd += [hex(off), os.path.join(build, path)]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL)
    outputs.append(full)

    # 4. separate parts for esptool
    parts_zip = os.path.join(out, f"{stem}-parts.zip")
    with zipfile.ZipFile(parts_zip, "w", zipfile.ZIP_DEFLATED) as z:
        args = [" ".join(options)]
        for off, path in parts:
            z.write(os.path.join(build, path), os.path.basename(path))
            args.append(f"{hex(off)} {os.path.basename(path)}")
        z.writestr("flash_args", "\n".join(args) + "\n")
        z.writestr(
            "FLASH.txt",
            "python -m esptool --chip esp32s3 -b 460800 --before default_reset "
            "--after hard_reset write_flash @flash_args\n",
        )
    outputs.append(parts_zip)

    with open(os.path.join(out, "SHA256SUMS.txt"), "w", encoding="utf-8", newline="\n") as f:
        for p in outputs:
            f.write(f"{hashlib.sha256(open(p, 'rb').read()).hexdigest()}  {os.path.basename(p)}\n")
    for p in outputs:
        print(f"{os.path.basename(p)}  {os.path.getsize(p) / 1048576:.2f} MB")


if __name__ == "__main__":
    main()
