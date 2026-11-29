#!/usr/bin/env python3
"""Auto-port: build Unleashed's app pack (xMasterX/all-the-plugins) for this ESP32 port.

qUnleashed's app catalog installs Flipper Zero (ARM Cortex-M) .fap files, which the ESP32
cannot run. This builds the same apps from source with buildFap.sh. Every app that builds
with 0 unresolved firmware symbols goes into an ESP32 app pack. On the device, the loader
runs the pack's build whenever an ARM .fap with the same appid is launched (see
components/loader/loader_esp32_pack.c), so apps installed through qUnleashed just work.

usage:
  atp_autoport.py build   <all-the-plugins dir> <out dir> [-j N] [--only appid ...]
  atp_autoport.py missing <out dir>           # firmware symbols the failed apps need
  atp_autoport.py fetch-catalog <category> <src root>
      download the app catalog's source bundles for one category (e.g. Bluetooth) into
      <src root>/apps_source_code/<alias>, ready for "build". Apps without a license file
      are listed and not unpacked: check their upstream repository first, or pass
      --allow-unlicensed to build them for your own device (don't redistribute those).

Output (<out dir>):
  apps_esp32/<appid>.fap   apps that built clean (copy to /ext/apps_esp32/ on the SD card)
  report.md                per-app result: ok / missing symbols / build error / skipped
  logs/<appid>.log         buildFap.sh output

Attack tools are not built (DENYLIST below), matching what this branch leaves out elsewhere.
The pack is built for your own card: individual apps carry their own licenses, so the built
.fap files are not meant to be committed to this repository.
"""
import concurrent.futures as cf
import json
import os
import re
import shutil
import subprocess
import sys

PORT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
BASH = r"C:\Program Files\Git\bin\bash.exe" if os.name == "nt" else "/bin/bash"

# Purely offensive tools, or ones whose main use is against other people's property.
DENYLIST = {
    "ble_spam": "floods nearby phones with pairing pop-ups",
    "combo_cracker": "cracks padlock combinations",
    "esp8266_deauther": "WiFi deauthentication attacks",
    "esp8266_wifi_deauther_v2": "WiFi deauthentication attacks",
    "evil_portal": "credential-phishing captive portal",
    "mifare_fuzzer": "access-card UID fuzzing",
    "nrf24_mouse_jacker": "MouseJack keystroke injection into others' wireless keyboards",
    "nrf24_mouse_jacker_ms": "MouseJack keystroke injection into others' wireless keyboards",
    "nrf24_sniffer": "finds MouseJack targets",
    "nrf24_sniffer_ms": "finds MouseJack targets",
    "ulc_brute": "brute-forces Ultralight C keys",
    "ulcfkey": "recovers Ultralight C keys from sniffed nonces",
    "ulcfkey_next": "recovers Ultralight C keys from sniffed nonces",
    "tesla_mod": "opens other people's Tesla charge ports",
    "tesla_mod_esp32_port": "opens other people's Tesla charge ports",
    "ble_spam_ofw": "floods nearby phones with pairing pop-ups",
    "magicband_plus_lights": "BLE Spam engine aimed at other people's MagicBands",
}


EXTRA_INCLUDES = " ".join([
    "lib",
    "lib/infrared",
    "lib/infrared/worker",
    "lib/infrared/encoder_decoder",
    "lib/infrared/signal",
    "lib/subghz",
    "tools/unleashed_port/fap_compat",
])


def find_apps(root):
    apps = {}
    for base in ("base_pack", "apps_source_code", "non_catalog_apps"):
        for dirpath, _, files in os.walk(os.path.join(root, base)):
            if "application.fam" not in files:
                continue
            fam = open(os.path.join(dirpath, "application.fam"), encoding="utf-8",
                       errors="replace").read()
            # EXTERNAL App() blocks; when a folder holds several (hid_ble also defines
            # hid_usb), prefer the one named after the folder, as the catalog does.
            found = []
            blocks = re.findall(r"App\((.*?)\n\)", fam, re.S)
            for block in blocks:
                if "FlipperAppType.EXTERNAL" not in block:
                    continue
                m = re.search(r'appid\s*=\s*"([^"]+)"', block)
                if not m:
                    continue
                cat = re.search(r'fap_category\s*=\s*"([^"]+)"', block)
                found.append((m.group(1), cat.group(1) if cat else "", block))
            if not found:
                continue
            folder = os.path.basename(dirpath)
            appid, category, block = next((f for f in found if f[0] == folder), found[0])
            info = {"dir": dirpath, "category": category}
            if len(blocks) > 1:
                # buildFap.sh reads the first App() of a manifest; build_one stages a
                # copy whose manifest holds only this app.
                info["fam_block"] = block
            apps.setdefault(appid, info)
    return apps


def to_bash_path(p):
    p = os.path.abspath(p).replace("\\", "/")
    if re.match(r"^[A-Za-z]:/", p):
        p = "/" + p[0].lower() + p[2:]
    return p


def build_one(appid, info, out):
    log_path = os.path.join(out, "logs", appid + ".log")
    app_dir = info["dir"]
    if info.get("fam_block"):
        app_dir = os.path.join(out, "staging", os.path.basename(info["dir"]))
        shutil.rmtree(app_dir, ignore_errors=True)
        shutil.copytree(info["dir"], app_dir)
        with open(os.path.join(app_dir, "application.fam"), "w", encoding="utf-8") as f:
            f.write("App(" + info["fam_block"] + "\n)\n")
    env_cmd = (
        "export IDF_PATH=/c/Espressif/frameworks/esp-idf-v5.4.1 "
        "PATH=\"/c/fz/.pyshim:/c/Espressif/tools/xtensa-esp-elf/esp-14.2.0_20241119/"
        "xtensa-esp-elf/bin:$PATH\"; "
        # Where the port keeps headers that Flipper apps include by their firmware-tree
        # names (infrared worker/transmit, subghz/types.h, ...), plus fap_compat/ shims for
        # the few apps that spell out full Flipper source paths.
        f"export FAP_EXTRA_INCLUDES=\"{EXTRA_INCLUDES}\"; "
        f"cd {to_bash_path(PORT)} && ./buildFap.sh {to_bash_path(app_dir)}"
    )
    try:
        r = subprocess.run([BASH, "-c", env_cmd], capture_output=True, timeout=600)
        log = (r.stdout + r.stderr).decode("utf-8", "replace").replace("\r\n", "\n")
    except subprocess.TimeoutExpired:
        log = "TIMEOUT"
    open(log_path, "w", encoding="utf-8").write(log)
    return classify(appid, info, out, log)


def classify(appid, info, out, log):
    log = log.replace("\r\n", "\n")

    missing = []
    m = re.search(r"\[!\] \d+ missing API symbols:\n((?:\s+\S+ \(hash=0x[0-9a-f]+\)\n)+)", log)
    if m:
        missing = re.findall(r"^\s+(\S+) \(hash=", m.group(1), re.M)
    built = re.search(r"✓ (\S+\.fap) \(", log)
    if not built:
        err = [l for l in log.splitlines() if "error" in l.lower()][:3]
        return appid, {"status": "build_error", "error": err, **info}
    fap = built.group(1)
    if fap.startswith("/c/"):
        fap = "C:/" + fap[3:]
    if missing:
        return appid, {"status": "missing_symbols", "missing": missing, **info}
    dst = os.path.join(out, "apps_esp32", appid + ".fap")
    shutil.copyfile(fap, dst)
    return appid, {"status": "ok", "size": os.path.getsize(dst), **info}


def cmd_build(root, out, jobs, only):
    os.makedirs(os.path.join(out, "apps_esp32"), exist_ok=True)
    os.makedirs(os.path.join(out, "logs"), exist_ok=True)
    apps = find_apps(root)
    if only:
        apps = {k: v for k, v in apps.items() if k in only}
    results = {}
    todo = {}
    for appid, info in sorted(apps.items()):
        if appid in DENYLIST:
            results[appid] = {"status": "skipped", "reason": DENYLIST[appid], **info}
        else:
            todo[appid] = info
    print(f"{len(apps)} apps, {len(todo)} to build, {len(results)} skipped", flush=True)
    with cf.ThreadPoolExecutor(max_workers=jobs) as ex:
        futs = [ex.submit(build_one, a, i, out) for a, i in todo.items()]
        for n, f in enumerate(cf.as_completed(futs), 1):
            appid, res = f.result()
            results[appid] = res
            print(f"[{n}/{len(todo)}] {appid}: {res['status']}", flush=True)
    json.dump(results, open(os.path.join(out, "results.json"), "w"), indent=1)
    write_report(out, results)


def write_report(out, results):
    by = {}
    for a, r in results.items():
        by.setdefault(r["status"], []).append(a)
    lines = ["# ESP32 app pack report", ""]
    for st in ("ok", "missing_symbols", "build_error", "skipped"):
        lines.append(f"- **{st}**: {len(by.get(st, []))}")
    lines += ["", "| app | status | detail |", "|---|---|---|"]
    for a in sorted(results):
        r = results[a]
        d = {"ok": f"{r.get('size', 0)} B", "skipped": r.get("reason", ""),
             "missing_symbols": ", ".join(r.get("missing", [])[:8]),
             "build_error": " / ".join(r.get("error", []))[:160].replace("|", "/")}[r["status"]]
        lines.append(f"| {a} | {r['status']} | {d} |")
    open(os.path.join(out, "report.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("\n".join(lines[:7]))


def cmd_reclassify(root, out):
    """Re-read the logs of a finished run (e.g. after a parser fix) without rebuilding."""
    apps = find_apps(root)
    old = json.load(open(os.path.join(out, "results.json")))
    results = {}
    for appid, info in apps.items():
        if appid in DENYLIST:
            results[appid] = {"status": "skipped", "reason": DENYLIST[appid], **info}
            continue
        lp = os.path.join(out, "logs", appid + ".log")
        if not os.path.exists(lp):
            if appid in old:
                results[appid] = old[appid]
            continue
        results[appid] = classify(appid, info, out, open(lp, encoding="utf-8").read())[1]
    json.dump(results, open(os.path.join(out, "results.json"), "w"), indent=1)
    write_report(out, results)


TOOLCHAIN = r"C:\Espressif\tools\xtensa-esp-elf\esp-14.2.0_20241119\xtensa-esp-elf"


def firmware_defined_symbols():
    """Global symbols the firmware can export: everything its component archives define
    (the final image drops what nothing uses yet, and exporting a symbol keeps it), plus
    the toolchain's C and math libraries."""
    nm = os.path.join(TOOLCHAIN, "bin", "xtensa-esp32s3-elf-nm.exe")
    if not os.path.exists(nm):
        nm = "xtensa-esp32s3-elf-nm"
    inputs = [os.path.join(PORT, "build_t_embed", "furi_esp32.elf")]
    for root, _, files in os.walk(os.path.join(PORT, "build_t_embed", "esp-idf")):
        inputs += [os.path.join(root, f) for f in files if f.endswith(".a")]
    libdir = os.path.join(TOOLCHAIN, "xtensa-esp-elf", "lib", "esp32s3")
    inputs += [os.path.join(libdir, "libm.a"), os.path.join(libdir, "libc.a")]
    defined = set()
    for i in range(0, len(inputs), 40):
        out = subprocess.run([nm, "--defined-only", "-g", *inputs[i:i + 40]],
                             capture_output=True).stdout.decode("utf-8", "replace")
        for line in out.splitlines():
            parts = line.split()
            if len(parts) >= 3 and parts[-2] in "TDRBVWtdrbvw":
                defined.add(parts[-1])
    return defined


def cmd_fix_symbols(out, apply):
    """Export every symbol the apps miss that the firmware already defines."""
    results = json.load(open(os.path.join(out, "results.json")))
    wanted = sorted({s for r in results.values() for s in r.get("missing", [])})
    defined = firmware_defined_symbols()
    exportable = [s for s in wanted if s in defined]
    absent = [s for s in wanted if s not in defined]
    print(f"{len(wanted)} missing symbols: {len(exportable)} defined in firmware, "
          f"{len(absent)} not in firmware")
    if absent:
        print("not in firmware (those apps need real porting):", " ".join(absent))
    if apply and exportable:
        env = dict(os.environ, PYTHONUTF8="1")
        subprocess.run([sys.executable, os.path.join(PORT, "tools", "add_symbol.py"), *exportable],
                       env=env, check=True)
        api = os.path.join(PORT, "components", "flipper_application", "flipper_application",
                           "firmware_api.c")
        txt = open(api, encoding="utf-8", newline="").read().replace("\r\n", "\n")
        open(api, "w", encoding="utf-8", newline="\n").write(txt)
    return exportable


CATALOG = "https://catalog.flipperzero.one/api/v0"
LICENSE_NAMES = ("license", "licence", "copying")


def cmd_fetch_catalog(category, root, allow_unlicensed=False):
    import io
    import urllib.request
    import zipfile

    def get(url):
        req = urllib.request.Request(url, headers={"User-Agent": "esp32-port-autoport"})
        return urllib.request.urlopen(req, timeout=60).read()

    cats = json.loads(get(f"{CATALOG}/category?limit=100"))
    cat = next((c for c in cats if c["name"].lower() == category.lower()), None)
    if not cat:
        sys.exit("categories: " + ", ".join(c["name"] for c in cats))
    apps = json.loads(get(f"{CATALOG}/0/application?limit=500&category_id={cat['_id']}"))
    dest = os.path.join(root, "apps_source_code")
    os.makedirs(dest, exist_ok=True)
    unlicensed = []
    for app in apps:
        alias = app["alias"]
        if alias in DENYLIST:
            print(f"skip {alias}: {DENYLIST[alias]}")
            continue
        bundle = zipfile.ZipFile(io.BytesIO(get(
            f"{CATALOG}/application/version/{app['current_version']['_id']}/bundle")))
        code = [n for n in bundle.namelist() if n.startswith("code/")]
        if not any(os.path.basename(n).lower().startswith(LICENSE_NAMES) for n in code):
            unlicensed.append(alias)
            if not allow_unlicensed:
                continue
        out = os.path.join(dest, alias)
        shutil.rmtree(out, ignore_errors=True)
        for n in code:
            if n.endswith("/"):
                continue
            target = os.path.normpath(os.path.join(out, n[len("code/"):]))
            if not target.startswith(os.path.normpath(out) + os.sep):
                continue  # path traversal in the archive
            os.makedirs(os.path.dirname(target), exist_ok=True)
            with open(target, "wb") as f:
                f.write(bundle.read(n))
        print(f"fetched {alias}")
    if unlicensed:
        print("no license file" + (" (fetched for personal use):" if allow_unlicensed
                                   else ", not fetched:"), " ".join(unlicensed))


def cmd_missing(out):
    results = json.load(open(os.path.join(out, "results.json")))
    count = {}
    for r in results.values():
        for s in r.get("missing", []):
            count[s] = count.get(s, 0) + 1
    for s, c in sorted(count.items(), key=lambda x: -x[1]):
        print(c, s)


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "build":
        args = sys.argv[2:]
        jobs = 8
        only = set()
        if "-j" in args:
            i = args.index("-j")
            jobs = int(args[i + 1])
            del args[i:i + 2]
        if "--only" in args:
            i = args.index("--only")
            only = set(args[i + 1:])
            args = args[:i]
        cmd_build(args[0], args[1], jobs, only)
    elif mode == "reclassify":
        cmd_reclassify(sys.argv[2], sys.argv[3])
    elif mode == "fetch-catalog":
        cmd_fetch_catalog(sys.argv[2], sys.argv[3], "--allow-unlicensed" in sys.argv)
    elif mode == "fix-symbols":
        cmd_fix_symbols(sys.argv[2], "--apply" in sys.argv)
    else:
        cmd_missing(sys.argv[2])
