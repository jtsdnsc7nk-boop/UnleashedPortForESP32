#!/usr/bin/env python3
"""k0zer0 Unleashed installer for the LilyGo T-Embed CC1101.

First install of k0zer0's Unleashed port over USB, no other tools needed. After this,
updates can also go through qFlipper ("Install from file").

The look follows qFlipper's layout (frameless window, grid background, pixel text,
info panel + device + INSTALL button, LOGS / status bar) in a red theme. All art is
drawn here: a pixel font and a T-Embed drawing, no Flipper assets.

The firmware is bundled as a *-parts.zip (built by tools/unleashed_port/make_release.py):
bootloader, partition table, app image, OTA data and a flash_args file with offsets.
Another parts.zip or a merged *-full.bin can be picked instead.

Flashing is done by esptool (GPL-2.0-or-later, https://github.com/espressif/esptool).
"""
import ctypes
import io
import math
import os
import queue
import re
import sys
import tempfile
import threading
import traceback
import zipfile
from contextlib import redirect_stderr, redirect_stdout

import tkinter as tk
from tkinter import filedialog

import esptool
import serial.tools.list_ports

APP_NAME = "k0zer0 Unleashed Installer"
APP_VERSION = "0.2.0"
BOARD_TAG = "+lilygo_t_embed_cc1101"
ESPRESSIF_VID = 0x303A  # ESP32-S3 built-in USB (USB-Serial/JTAG)
FLIPPER_VID = 0x0483  # this port's qFlipper mode (Flipper USB IDs); esptool can't use it

W, H = 834, 497
LOG_H = 200

BLACK = "#000000"
GRID = "#260606"
ACCENT = "#ff3131"
ACCENT_HI = "#ff6e6e"
LINK = "#ff5a4a"
LABEL = "#b33232"
DARK = "#3b0808"
DARK_HI = "#5c0d0d"
BODY = "#160303"
GREEN = "#36e05a"
GREEN_BG = "#0b3a14"

# ── pixel font (5x7) ────────────────────────────────────────────────────────────
_GLYPHS = """
A .111. 1...1 1...1 11111 1...1 1...1 1...1
B 1111. 1...1 1...1 1111. 1...1 1...1 1111.
C .111. 1...1 1.... 1.... 1.... 1...1 .111.
D 1111. 1...1 1...1 1...1 1...1 1...1 1111.
E 11111 1.... 1.... 1111. 1.... 1.... 11111
F 11111 1.... 1.... 1111. 1.... 1.... 1....
G .111. 1...1 1.... 1.111 1...1 1...1 .1111
H 1...1 1...1 1...1 11111 1...1 1...1 1...1
I .111. ..1.. ..1.. ..1.. ..1.. ..1.. .111.
J ..111 ...1. ...1. ...1. ...1. 1..1. .11..
K 1...1 1..1. 1.1.. 11... 1.1.. 1..1. 1...1
L 1.... 1.... 1.... 1.... 1.... 1.... 11111
M 1...1 11.11 1.1.1 1.1.1 1...1 1...1 1...1
N 1...1 11..1 1.1.1 1..11 1...1 1...1 1...1
O .111. 1...1 1...1 1...1 1...1 1...1 .111.
P 1111. 1...1 1...1 1111. 1.... 1.... 1....
Q .111. 1...1 1...1 1...1 1.1.1 1..1. .11.1
R 1111. 1...1 1...1 1111. 1.1.. 1..1. 1...1
S .1111 1.... 1.... .111. ....1 ....1 1111.
T 11111 ..1.. ..1.. ..1.. ..1.. ..1.. ..1..
U 1...1 1...1 1...1 1...1 1...1 1...1 .111.
V 1...1 1...1 1...1 1...1 1...1 .1.1. ..1..
W 1...1 1...1 1...1 1.1.1 1.1.1 1.1.1 .1.1.
X 1...1 1...1 .1.1. ..1.. .1.1. 1...1 1...1
Y 1...1 1...1 .1.1. ..1.. ..1.. ..1.. ..1..
Z 11111 ....1 ...1. ..1.. .1... 1.... 11111
0 .111. 1...1 1..11 1.1.1 11..1 1...1 .111.
1 ..1.. .11.. ..1.. ..1.. ..1.. ..1.. .111.
2 .111. 1...1 ....1 ...1. ..1.. .1... 11111
3 11111 ...1. ..1.. ...1. ....1 1...1 .111.
4 ...1. ..11. .1.1. 1..1. 11111 ...1. ...1.
5 11111 1.... 1111. ....1 ....1 1...1 .111.
6 ..11. .1... 1.... 1111. 1...1 1...1 .111.
7 11111 ....1 ...1. ..1.. .1... .1... .1...
8 .111. 1...1 1...1 .111. 1...1 1...1 .111.
9 .111. 1...1 1...1 .1111 ....1 ...1. .11..
. ..... ..... ..... ..... ..... .11.. .11..
, ..... ..... ..... ..... .11.. ..1.. .1...
: ..... .11.. .11.. ..... .11.. .11.. .....
- ..... ..... ..... 11111 ..... ..... .....
_ ..... ..... ..... ..... ..... ..... 11111
/ ....1 ....1 ...1. ..1.. .1... 1.... 1....
( ...1. ..1.. .1... .1... .1... ..1.. ...1.
) .1... ..1.. ...1. ...1. ...1. ..1.. .1...
! ..1.. ..1.. ..1.. ..1.. ..1.. ..... ..1..
? .111. 1...1 ....1 ...1. ..1.. ..... ..1..
% 11..1 11..1 ...1. ..1.. .1... 1..11 1..11
+ ..... ..1.. ..1.. 11111 ..1.. ..1.. .....
> .1... ..1.. ...1. ....1 ...1. ..1.. .1...
< ...1. ..1.. .1... 1.... .1... ..1.. ...1.
' ..1.. ..1.. ..... ..... ..... ..... .....
= ..... ..... 11111 ..... 11111 ..... .....
* ..... ..1.. 1.1.1 .111. 1.1.1 ..1.. .....
"""
FONT = {}
for _line in _GLYPHS.strip().splitlines():
    _ch, *_rows = _line.split()
    FONT[_ch] = _rows
FONT[" "] = ["....."] * 7


def text_width(text, px):
    return len(text) * 6 * px - px


def pixel_text(c, x, y, text, px, color, tag=None, anchor="nw", shadow=None):
    """Draw blocky text on canvas c. anchor: nw, n (centred) or ne."""
    w = text_width(text, px)
    if anchor == "n":
        x -= w // 2
    elif anchor == "ne":
        x -= w
    tags = tag if isinstance(tag, tuple) else (tag,) if tag else ()
    for i, ch in enumerate(text.upper()):
        rows = FONT.get(ch, FONT[" "])
        cx = x + i * 6 * px
        for r, row in enumerate(rows):
            # merge horizontal runs into one rectangle
            col = 0
            while col < 5:
                if row[col] != "1":
                    col += 1
                    continue
                start = col
                while col < 5 and row[col] == "1":
                    col += 1
                x0, y0 = cx + start * px, y + r * px
                x1, y1 = cx + col * px, y0 + px
                if shadow:
                    c.create_rectangle(x0 + px, y0 + px, x1 + px, y1 + px, fill=shadow,
                                       outline="", tags=tags)
                c.create_rectangle(x0, y0, x1, y1, fill=color, outline="", tags=tags)
    return w


def round_rect(c, x0, y0, x1, y1, r, **kw):
    pts = [x0 + r, y0, x1 - r, y0, x1, y0, x1, y0 + r, x1, y1 - r, x1, y1, x1 - r, y1,
           x0 + r, y1, x0, y1, x0, y1 - r, x0, y0 + r, x0, y0]
    return c.create_polygon(pts, smooth=True, **kw)


def wrap(text, width):
    out = []
    for para in text.upper().split("\n"):
        line = ""
        for word in para.split():
            while len(word) > width:
                if line:
                    out.append(line)
                    line = ""
                out.append(word[:width])
                word = word[width:]
            if len(line) + len(word) + (1 if line else 0) > width:
                out.append(line)
                line = word
            else:
                line = f"{line} {word}" if line else word
        out.append(line)
    return out


# ── firmware / esptool plumbing ─────────────────────────────────────────────────
def resource(name):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, name)


def bundled_firmware():
    folder = resource("firmware")
    if os.path.isdir(folder):
        for f in sorted(os.listdir(folder)):
            if f.endswith("-parts.zip"):
                return os.path.join(folder, f)
    return None


def app_image_version(data):
    """Version string of an ESP32 app image, or None if it isn't one."""
    if len(data) < 80 or data[0] != 0xE9:
        return None
    if int.from_bytes(data[32:36], "little") != 0xABCD5432:
        return None
    return data[48:80].split(b"\0")[0].decode(errors="replace")


class Firmware:
    """Firmware to write: a list of (offset, path) plus flash options."""

    def __init__(self, path):
        self.path = path
        self.tmp = tempfile.mkdtemp(prefix="tembed_fw_")
        self.options = ["--flash_mode", "dio", "--flash_freq", "80m", "--flash_size", "16MB"]
        self.parts = []
        self.version = None
        if path.lower().endswith(".zip"):
            self._load_zip(path)
        elif path.lower().endswith(".bin"):
            self._load_full(path)
        else:
            raise ValueError("Pick a *-parts.zip or *-full.bin file.")
        if not self.version:
            raise ValueError("No firmware app image found in this file.")
        if not self.version.endswith(BOARD_TAG):
            raise ValueError(
                f"This firmware ({self.version}) is not built for the T-Embed CC1101.")

    def _load_zip(self, path):
        with zipfile.ZipFile(path) as z:
            names = z.namelist()
            if "flash_args" not in names:
                raise ValueError("flash_args missing: not a parts.zip from a release.")
            lines = z.read("flash_args").decode().splitlines()
            self.options = lines[0].split()
            for line in lines[1:]:
                m = re.match(r"(0x[0-9a-fA-F]+)\s+(\S+)", line.strip())
                if not m:
                    continue
                name = os.path.basename(m.group(2))
                if name not in names:
                    raise ValueError(f"{name} listed in flash_args but missing.")
                data = z.read(name)
                out = os.path.join(self.tmp, name)
                with open(out, "wb") as f:
                    f.write(data)
                off = int(m.group(1), 16)
                self.parts.append((off, out))
                if off == 0x10000:
                    self.version = app_image_version(data)

    def _load_full(self, path):
        with open(path, "rb") as f:
            f.seek(0x10000)
            head = f.read(80)
        self.version = app_image_version(head)
        self.parts.append((0, path))

    def written_before(self, addr):
        """Fraction of the image written when esptool reports writing at addr."""
        sizes = [(off, os.path.getsize(p)) for off, p in self.parts]
        total = sum(n for _, n in sizes)
        done = 0
        for off, n in sorted(sizes):
            if off <= addr < off + n:
                return (done + addr - off) / total
            if addr >= off + n:
                done += n
        return None

    @property
    def short_version(self):
        return self.version.split("+")[0] if self.version else "?"


ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


class LineSink(io.TextIOBase):
    """File-like object that hands esptool's output to the GUI, \\r and \\n aware."""

    def __init__(self, q):
        self.q = q
        self.buf = ""

    def write(self, s):
        self.buf += s
        while True:
            idx = min((i for i in (self.buf.find("\n"), self.buf.find("\r")) if i >= 0),
                      default=-1)
            if idx < 0:
                break
            line, self.buf = self.buf[:idx], self.buf[idx + 1:]
            line = ANSI.sub("", line).strip()
            if line:
                self.q.put(("line", line))
        return len(s)

    def flush(self):
        pass

    def isatty(self):
        return True


def scan_ports():
    """[(device, kind)] with kind 'esp', 'qflipper' or 'other'; T-Embed candidates first."""
    out = []
    for p in serial.tools.list_ports.comports():
        kind = "esp" if p.vid == ESPRESSIF_VID else "qflipper" if p.vid == FLIPPER_VID else \
            "other"
        if kind == "other" and not p.vid:
            continue  # Bluetooth / legacy COM ports
        out.append((p.device, kind))
    out.sort(key=lambda t: ({"esp": 0, "qflipper": 1}.get(t[1], 2), t[0]))
    return out


def set_appwindow(root):
    """Give the frameless window a taskbar button (Windows)."""
    try:
        hwnd = ctypes.windll.user32.GetParent(root.winfo_id())
        style = ctypes.windll.user32.GetWindowLongW(hwnd, -20)
        style = (style & ~0x00000080) | 0x00040000  # -TOOLWINDOW +APPWINDOW
        ctypes.windll.user32.SetWindowLongW(hwnd, -20, style)
        root.withdraw()
        root.after(10, root.deiconify)
    except Exception:
        pass


def make_icon(root):
    img = tk.PhotoImage(width=32, height=32)
    img.put(BLACK, to=(0, 0, 32, 32))
    img.put(ACCENT, to=(0, 0, 32, 2))
    img.put(ACCENT, to=(0, 30, 32, 32))
    img.put(ACCENT, to=(0, 0, 2, 32))
    img.put(ACCENT, to=(30, 0, 32, 32))
    for ci, ch in enumerate("K0"):
        for r, row in enumerate(FONT[ch]):
            for col, bit in enumerate(row):
                if bit == "1":
                    x, y = 4 + ci * 13 + col * 2, 6 + r * 3
                    img.put(ACCENT, to=(x, y, x + 2, y + 3))
    root.iconphoto(True, img)
    return img


# ── the app ─────────────────────────────────────────────────────────────────────
class App:
    def __init__(self, root):
        self.root = root
        self.q = queue.Queue()
        self.busy = False
        self.firmware = None
        self.erase = True
        self.port = None
        self.port_kind = None
        self.user_port = None
        self.ports = []
        self.tab = 0
        self.view = None
        self.progress = 0.0
        self.phase = None
        self.status = "WAITING FOR DEVICES ..."
        self.info = {"CHIP": "-", "FLASH": "-", "MAC": "-"}
        self.logs_open = False
        self._minimizing = False
        self.dlg_open = False

        root.title(APP_NAME)
        root.configure(bg=BLACK)
        root.overrideredirect(True)
        sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
        root.geometry(f"{W}x{H}+{(sw - W) // 2}+{(sh - H) // 3}")
        self._icon = make_icon(root)
        root.bind("<Map>", self._on_map)

        self.c = tk.Canvas(root, width=W, height=H, bg=BLACK, highlightthickness=0)
        self.c.place(x=0, y=0)
        self.log = tk.Text(root, bg=BLACK, fg=ACCENT, relief="flat", font=("Consolas", 9),
                           state="disabled", highlightthickness=2,
                           highlightbackground=ACCENT, highlightcolor=ACCENT,
                           insertbackground=ACCENT, selectbackground=DARK_HI)

        self.c.bind("<ButtonPress-1>", self._drag_start)
        self.c.bind("<B1-Motion>", self._drag_move)

        fw = bundled_firmware()
        if fw:
            self.set_firmware(fw, quiet=True)

        self.draw_static()
        self.scan()
        root.after(60, lambda: set_appwindow(root))
        root.after(100, self.poll)

    # window chrome ---------------------------------------------------------------
    def _drag_start(self, e):
        self._drag = (e.x, e.y) if e.y < 34 else None

    def _drag_move(self, e):
        if self._drag:
            x = self.root.winfo_x() + e.x - self._drag[0]
            y = self.root.winfo_y() + e.y - self._drag[1]
            self.root.geometry(f"+{x}+{y}")

    def minimize(self):
        self._minimizing = True
        self.root.overrideredirect(False)
        self.root.iconify()

    def _on_map(self, _e):
        if self._minimizing and self.root.state() == "normal":
            self._minimizing = False
            self.root.overrideredirect(True)
            self.root.after(10, lambda: set_appwindow(self.root))

    def close(self):
        if self.busy:
            self.dialog("INSTALL RUNNING", "Closing now can leave the T-Embed without working "
                        "firmware. You can run the installer again to fix it.\nClose anyway?",
                        ("CANCEL", "CLOSE"),
                        lambda b: b == "CLOSE" and self.root.destroy())
            return
        self.root.destroy()

    def button(self, tag, cb):
        c = self.c
        c.tag_bind(tag, "<Button-1>", lambda e: (cb(), "break")[1])
        c.tag_bind(tag, "<Enter>", lambda e: c.config(cursor="hand2"))
        c.tag_bind(tag, "<Leave>", lambda e: c.config(cursor=""))

    def hover_fill(self, tag, item, normal, hot):
        c = self.c
        c.tag_bind(tag, "<Enter>", lambda e: (c.config(cursor="hand2"),
                                              c.itemconfig(item, fill=hot)), add="+")
        c.tag_bind(tag, "<Leave>", lambda e: (c.config(cursor=""),
                                              c.itemconfig(item, fill=normal)), add="+")

    # static layer ----------------------------------------------------------------
    def draw_static(self):
        c = self.c
        c.delete("static")
        for x in range(0, W, 26):
            c.create_line(x, 0, x, H, fill=GRID, tags="static")
        for y in range(0, H, 26):
            c.create_line(0, y, W, y, fill=GRID, tags="static")
        # minimise / close
        c.create_line(767, 22, 781, 22, fill=ACCENT, width=2, tags=("static", "min"))
        c.create_rectangle(760, 6, 788, 30, fill=BLACK, stipple="gray12", outline="",
                           tags=("static", "min"))
        c.create_line(799, 10, 813, 24, fill=ACCENT, width=2, tags=("static", "close"))
        c.create_line(813, 10, 799, 24, fill=ACCENT, width=2, tags=("static", "close"))
        c.create_rectangle(792, 4, 820, 30, fill=BLACK, stipple="gray12", outline="",
                           tags=("static", "close"))
        self.button("min", self.minimize)
        self.button("close", self.close)
        # main card
        round_rect(c, 10, 36, W - 10, 432, 12, fill="", outline=ACCENT, width=2, tags="static")
        pixel_text(c, W - 26, 46, APP_VERSION, 1, LABEL, "static", anchor="ne")
        # LOGS button + status bar
        self.logs_btn = round_rect(c, 10, 445, 118, 487, 8, fill=DARK, outline=ACCENT, width=2,
                                   tags=("static", "logs"))
        self.draw_chevron()
        pixel_text(c, 52, 459, "LOGS", 2, ACCENT, ("logs"), anchor="nw")
        c.addtag_withtag("static", "logs")
        self.button("logs", self.toggle_logs)
        self.hover_fill("logs", self.logs_btn, DARK, DARK_HI)
        c.create_rectangle(134, 445, W - 10, 487, fill=DARK, outline="", tags="static")
        c.create_oval(146, 456, 166, 476, outline=ACCENT, width=2, tags="static")
        pixel_text(c, 154, 460, "I", 1, ACCENT, "static")
        self.draw_status()

    def draw_chevron(self):
        c = self.c
        c.delete("chev")
        if self.logs_open:
            pts = (24, 470, 32, 462, 40, 470)
        else:
            pts = (24, 462, 32, 470, 40, 462)
        c.create_line(*pts, fill=ACCENT, width=2, tags=("static", "logs", "chev"))

    def draw_status(self):
        c = self.c
        c.delete("status")
        text = self.status
        max_chars = (W - 10 - 180) // 12
        if len(text) > max_chars:
            text = text[:max_chars - 3] + "..."
        pixel_text(c, 178, 459, text, 2, ACCENT, "status")

    def set_status(self, text):
        self.status = text.upper()
        self.draw_status()

    # T-Embed drawing -------------------------------------------------------------
    def draw_tembed(self, x, y, s, tag, cable=False):
        c = self.c
        S = lambda v: v * s  # noqa: E731
        px = max(1, round(2 * s))
        c.create_line(x + S(14), y + S(40), x + S(14), y + S(8), fill=ACCENT, width=max(2, S(4)),
                      tags=tag)
        c.create_oval(x + S(8), y, x + S(20), y + S(12), outline=ACCENT, width=2, tags=tag)
        round_rect(c, x + S(24), y + S(20), x + S(336), y + S(150), S(26), fill=BODY,
                   outline=ACCENT, width=3, tags=tag)
        round_rect(c, x + S(34), y + S(30), x + S(326), y + S(140), S(18), fill="",
                   outline=DARK_HI, width=1, tags=tag)
        round_rect(c, x + S(50), y + S(38), x + S(224), y + S(124), S(8), fill=BLACK,
                   outline=ACCENT, width=2, tags=tag)
        c.create_rectangle(x + S(58), y + S(46), x + S(216), y + S(116), fill=ACCENT,
                           outline="", tags=tag)
        items = ["SUB-GHZ", "NFC", "K0ZER0 PORT"] if not cable else ["SUB-GHZ", "INFRARED",
                                                                     "BAD USB"]
        for i, it in enumerate(items):
            ty = y + S(52) + i * S(21)
            pixel_text(c, x + S(137), ty, it, px, BLACK, tag, anchor="n")
        ty = y + S(52) + 2 * S(21)
        c.create_rectangle(x + S(66), ty - S(4), x + S(208), ty + S(18), outline=BLACK,
                           width=max(1, round(s)), tags=tag)
        cx, cy, r = x + S(280), y + S(85), S(40)
        c.create_oval(cx - r, cy - r, cx + r, cy + r, fill=BLACK, outline=ACCENT, width=3,
                      tags=tag)
        for k in range(16):
            a = k * math.pi / 8
            c.create_line(cx + math.cos(a) * S(30), cy + math.sin(a) * S(30),
                          cx + math.cos(a) * S(36), cy + math.sin(a) * S(36), fill=DARK_HI,
                          width=2, tags=tag)
        c.create_oval(cx - S(15), cy - S(15), cx + S(15), cy + S(15), outline=ACCENT, width=2,
                      tags=tag)
        pixel_text(c, x + S(137), y + S(130), "T-EMBED", px, ACCENT, tag, anchor="n")
        c.create_rectangle(x + S(336), y + S(74), x + S(344), y + S(96), outline=ACCENT,
                           width=2, tags=tag)
        if cable:
            c.create_rectangle(x + S(372), y + S(66), x + S(428), y + S(104), fill=BLACK,
                               outline=ACCENT, width=2, tags=tag)
            c.create_rectangle(x + S(352), y + S(76), x + S(372), y + S(94), outline=ACCENT,
                               width=2, tags=tag)
            ay = y + S(85)
            c.create_line(x + S(416), ay, x + S(386), ay, fill=ACCENT, width=2, tags=tag)
            c.create_line(x + S(394), ay - S(7), x + S(386), ay, x + S(394), ay + S(7),
                          fill=ACCENT, width=2, tags=tag)
            for dy in (-6, 6):
                c.create_line(x + S(428), ay + S(dy), x + S(540), ay + S(dy), fill=ACCENT,
                              width=2, tags=tag)

    # views -----------------------------------------------------------------------
    def render(self):
        self.c.delete("view")
        if self.port is None:
            self.view = "wait"
            self.draw_wait()
        else:
            self.view = "device"
            self.draw_device_view()
        self.c.tag_raise("status")

    def draw_wait(self):
        c = self.c
        pixel_text(c, W // 2, 58, "K0ZER0 PORT", 5, ACCENT, "view", anchor="n", shadow=DARK_HI)
        self.draw_tembed(95, 115, 1.17, "view", cable=True)
        pixel_text(c, W // 2, 326, "CONNECT YOUR T-EMBED", 4, ACCENT, "view", anchor="n",
                   shadow=DARK_HI)
        pixel_text(c, W // 2, 375, "USE A USB-C DATA CABLE. NOT DETECTED? UNPLUG IT,", 1,
                   LABEL, "view", anchor="n")
        pixel_text(c, W // 2, 389, "HOLD THE WHEEL BUTTON (BOOT), PLUG IT IN, RELEASE.", 1,
                   LABEL, "view", anchor="n")
        pixel_text(c, W // 2, 407, "THEN THIS SCREEN SWITCHES BY ITSELF.", 1, LABEL, "view",
                   anchor="n")

    def draw_device_view(self):
        c = self.c
        # title + connected badge
        pixel_text(c, 424, 54, "K0ZER0 PORT", 4, ACCENT, "view", shadow=DARK_HI)
        ok = self.port_kind == "esp"
        bx = 424 + text_width("K0ZER0 PORT", 4) + 12
        c.create_rectangle(bx, 52, bx + 76, 66, fill=GREEN_BG if ok else DARK, outline="",
                           tags="view")
        pixel_text(c, bx + 5, 56, "CONNECTED" if ok else "QFLIPPER", 1, GREEN if ok else ACCENT,
                   "view")
        c.create_rectangle(bx, 70, bx + 76, 84, fill=GREEN_BG if ok else DARK, outline="",
                           tags="view")
        pixel_text(c, bx + 5, 74, self.port, 1, GREEN if ok else ACCENT, "view")

        self.draw_tembed(456, 102, 0.98, "view")

        # tabs + panel
        self.draw_panel()

        # INSTALL button / progress
        self.draw_action()

    def draw_panel(self):
        c = self.c
        c.delete("panel")
        tag = ("view", "panel")
        x0, y0, x1, y1 = 38, 102, 392, 304
        c.create_line(x0, y0 + 10, x0, y1 - 8, fill=ACCENT, width=2, tags=tag)
        c.create_line(x1, y0 + 10, x1, y1 - 8, fill=ACCENT, width=2, tags=tag)
        c.create_line(x0 + 8, y1, x1 - 8, y1, fill=ACCENT, width=2, tags=tag)
        c.create_arc(x0, y1 - 16, x0 + 16, y1, start=180, extent=90, style="arc",
                     outline=ACCENT, width=2, tags=tag)
        c.create_arc(x1 - 16, y1 - 16, x1, y1, start=270, extent=90, style="arc",
                     outline=ACCENT, width=2, tags=tag)
        c.create_line(x0 + 136, y0, x1 - 8, y0, fill=ACCENT, width=2, tags=tag)
        c.create_arc(x1 - 16, y0, x1, y0 + 16, start=0, extent=90, style="arc",
                     outline=ACCENT, width=2, tags=tag)
        for i in range(3):
            tx = x0 + i * 45
            t = f"tab{i}"
            sel = i == self.tab
            c.create_rectangle(tx, 66, tx + 45, y0 + (2 if sel else 0),
                               fill=ACCENT if sel else BLACK, outline=ACCENT, width=2,
                               tags=tag + (t,))
            col = BLACK if sel else ACCENT
            ix, iy = tx + 22, 84
            if i == 0:
                c.create_oval(ix - 10, iy - 10, ix + 10, iy + 10, outline=col, width=2,
                              tags=tag + (t,))
                pixel_text(c, ix - 2, iy - 4, "I", 1, col, tag + (t,))
            elif i == 1:  # wrench
                c.create_line(ix - 9, iy + 9, ix + 3, iy - 3, fill=col, width=4,
                              tags=tag + (t,))
                c.create_oval(ix, iy - 11, ix + 11, iy, outline=col, width=3, tags=tag + (t,))
            else:  # document
                c.create_rectangle(ix - 8, iy - 11, ix + 8, iy + 11, outline=col, width=2,
                                   tags=tag + (t,))
                for k in range(3):
                    c.create_line(ix - 4, iy - 4 + k * 5, ix + 5, iy - 4 + k * 5, fill=col,
                                  width=2, tags=tag + (t,))
            c.addtag_withtag("view", "panel")
            self.button(t, lambda i=i: self.select_tab(i))

        if self.tab == 0:
            fw = self.firmware.short_version + " BY K0ZER0" if self.firmware else "NONE"
            rows = [("INSTALLS", fw), ("BOARD", "T-EMBED CC1101"), ("CHIP", self.info["CHIP"]),
                    ("FLASH", self.info["FLASH"]), ("MAC", self.info["MAC"]),
                    ("PORT", self.port or "-")]
            for i, (k, v) in enumerate(rows):
                y = 124 + i * 28
                pixel_text(c, 160, y, k, 2, ACCENT if i == 0 else LABEL, "panel", anchor="ne")
                pixel_text(c, 176, y, v[:18], 2, ACCENT, "panel")
        elif self.tab == 1:
            items = [("opt_erase", f"> CLEAN INSTALL: {'ON' if self.erase else 'OFF'}"),
                     ("opt_file", "> PICK FIRMWARE FILE"),
                     ("opt_port", "> CHANGE PORT")]
            for i, (t, text) in enumerate(items):
                y = 124 + i * 30
                c.create_rectangle(52, y - 6, 380, y + 20, fill=BLACK, stipple="gray12",
                                   outline="", tags=("view", "panel", t))
                pixel_text(c, 58, y, text, 2, LINK, ("view", "panel", t))
            self.button("opt_erase", self.toggle_erase)
            self.button("opt_file", self.pick_firmware)
            self.button("opt_port", self.cycle_port)
            help_lines = ["CLEAN INSTALL ERASES THE WHOLE", "FLASH FIRST (SD CARD UNTOUCHED).",
                          "NOT CONNECTING? UNPLUG, HOLD THE", "WHEEL BUTTON, PLUG IN, RELEASE."]
            for i, line in enumerate(help_lines):
                pixel_text(c, 58, 222 + i * 16, line, 1, LABEL, "panel")
        else:
            lines = [("LEGAL USE", ACCENT), ("ONLY SCAN, TRANSMIT OR TEST", LABEL),
                     ("DEVICES YOU OWN OR MAY TEST.", LABEL), ("RADIO RULES DEPEND ON REGION.", LABEL),
                     ("ROLLING CODES: DECODE-ONLY.", LABEL), ("", LABEL),
                     ("FLASHER: ESPTOOL (GPL-2.0)", LABEL), (f"INSTALLER {APP_VERSION} BY K0ZER0",
                                                              LABEL)]
            for i, (line, col) in enumerate(lines):
                pixel_text(c, 58, 120 + i * 21, line, 2 if i == 0 else 1, col, "panel")
        c.addtag_withtag("view", "panel")

    def draw_action(self):
        c = self.c
        c.delete("action")
        tag = ("view", "action")
        x0, y0, x1, y1 = 476, 296, 760, 352
        if self.busy:
            c.create_rectangle(x0, y0 + 12, x1, y1 - 12, fill=BLACK, outline=ACCENT, width=2,
                               tags=tag)
            fill_w = int((x1 - x0 - 8) * self.progress / 100)
            if fill_w > 0:
                c.create_rectangle(x0 + 4, y0 + 16, x0 + 4 + fill_w, y1 - 16, fill=ACCENT,
                                   outline="", tags=tag)
            pixel_text(c, (x0 + x1) // 2, y1 + 8, f"{int(self.progress)}%", 2, ACCENT, "action",
                       anchor="n")
        else:
            enabled = self.port_kind == "esp" or (self.port_kind == "other")
            btn = round_rect(c, x0, y0, x1, y1, 8, fill=DARK, outline=ACCENT if enabled else
                             LABEL, width=2, tags=tag + ("install",))
            pixel_text(c, (x0 + x1) // 2, y0 + 11, "INSTALL", 5, ACCENT if enabled else LABEL,
                       "install", anchor="n")
            c.addtag_withtag("view", "install")
            c.addtag_withtag("action", "install")
            if enabled:
                self.button("install", self.start)
                self.hover_fill("install", btn, DARK, DARK_HI)
            # links
            a = f"CLEAN: {'ON' if self.erase else 'OFF'}"
            b = "INSTALL FROM FILE"
            wa, wb = text_width(a, 2), text_width(b, 2)
            lx = (x0 + x1) // 2 - (wa + wb + 28) // 2
            for t, text, w, x in (("lnk_erase", a, wa, lx), ("lnk_file", b, wb, lx + wa + 28)):
                c.create_rectangle(x - 2, y1 + 14, x + w + 2, y1 + 38, fill=BLACK,
                                   stipple="gray12", outline="", tags=t)
                pixel_text(c, x, y1 + 18, text, 2, LINK, t)
                c.create_line(x, y1 + 35, x + w, y1 + 35, fill=LINK, width=2, tags=t)
                c.addtag_withtag("view", t)
                c.addtag_withtag("action", t)
            self.button("lnk_erase", self.toggle_erase)
            self.button("lnk_file", self.pick_firmware)

    # in-app dialog (instead of native message boxes) ------------------------------
    def dialog(self, title, text, buttons=("OK",), cb=None):
        c = self.c
        c.delete("dlg")
        self.dlg_open = True
        c.create_rectangle(0, 0, W, H, fill=BLACK, stipple="gray50", outline="",
                           tags=("dlg", "dlgshade"))
        c.tag_bind("dlgshade", "<Button-1>", lambda e: "break")
        lines = wrap(text, 44)[:12]
        bw, bh = 580, 110 + len(lines) * 20
        x0, y0 = (W - bw) // 2, max(40, (H - bh) // 2 - 10)
        round_rect(c, x0, y0, x0 + bw, y0 + bh, 10, fill=BLACK, outline=ACCENT, width=2,
                   tags="dlg")
        c.create_rectangle(x0 + 2, y0 + 2, x0 + bw - 2, y0 + 34, fill=DARK, outline="",
                           tags="dlg")
        pixel_text(c, x0 + 16, y0 + 11, title, 2, ACCENT, "dlg")
        for i, line in enumerate(lines):
            pixel_text(c, x0 + 20, y0 + 50 + i * 20, line, 2, ACCENT_HI if i == 0 else LABEL,
                       "dlg")
        bx1 = x0 + bw - 16
        for i, label in enumerate(reversed(buttons)):
            tw = text_width(label, 2)
            bx0 = bx1 - tw - 36
            by0 = y0 + bh - 46
            t = f"dlgbtn{i}"
            r = round_rect(c, bx0, by0, bx1, by0 + 32, 6, fill=DARK, outline=ACCENT, width=2,
                           tags=("dlg", t))
            pixel_text(c, bx0 + 18, by0 + 9, label, 2, ACCENT, ("dlg", t))

            def done(label=label):
                c.delete("dlg")
                self.dlg_open = False
                if cb:
                    cb(label)
            self.button(t, done)
            self.hover_fill(t, r, DARK, DARK_HI)
            bx1 = bx0 - 12

    def alert(self, title, text):
        self.dialog(title, text)

    # actions ---------------------------------------------------------------------
    def select_tab(self, i):
        if self.busy:
            return
        self.tab = i
        self.draw_panel()

    def toggle_erase(self):
        if self.busy:
            return
        self.erase = not self.erase
        self.render()

    def cycle_port(self):
        if self.busy or not self.ports:
            return
        devs = [d for d, _ in self.ports]
        i = devs.index(self.port) if self.port in devs else -1
        self.user_port = devs[(i + 1) % len(devs)]
        self.scan()

    def toggle_logs(self):
        self.logs_open = not self.logs_open
        if self.logs_open:
            self.root.geometry(f"{W}x{H + LOG_H}")
            self.log.place(x=10, y=H + 2, width=W - 20, height=LOG_H - 12)
        else:
            self.log.place_forget()
            self.root.geometry(f"{W}x{H}")
        self.draw_chevron()

    def write_log(self, text):
        self.log.configure(state="normal")
        self.log.insert("end", text + "\n")
        self.log.see("end")
        self.log.configure(state="disabled")

    def set_firmware(self, path, quiet=False):
        try:
            fw = Firmware(path)
        except Exception as e:
            if not quiet:
                self.alert("WRONG FILE", str(e))
            return
        self.firmware = fw
        self.write_log(f"Firmware: {fw.version} ({os.path.basename(path)})")
        if self.view:
            self.set_status(f"LOADED {fw.short_version} FROM FILE")
            self.render()

    def pick_firmware(self):
        if self.busy:
            return
        path = filedialog.askopenfilename(
            title="Pick firmware", filetypes=[("T-Embed firmware", "*-parts.zip *-full.bin"),
                                              ("All files", "*.*")])
        if path:
            self.set_firmware(path)

    def scan(self):
        if not self.busy:
            ports = scan_ports()
            self.ports = ports
            kinds = dict(ports)
            if self.user_port in kinds:
                port = self.user_port
            else:
                self.user_port = None
                port = next((d for d, k in ports if k in ("esp", "qflipper")), None)
            kind = kinds.get(port)
            if (port, kind) != (self.port, self.port_kind) or self.view is None:
                if port != self.port:
                    self.info = {"CHIP": "-", "FLASH": "-", "MAC": "-"}
                self.port, self.port_kind = port, kind
                if port is None:
                    self.set_status("WAITING FOR DEVICES ...")
                elif kind == "qflipper":
                    self.set_status("QFLIPPER MODE: CLOSE QFLIPPER OR DISABLE IT ON DEVICE")
                elif kind == "esp":
                    self.set_status("READY.")
                else:
                    self.set_status(f"{port}: UNKNOWN DEVICE, INSTALL AT OWN RISK")
                self.render()
        self.root.after(1500, self.scan)

    def start(self):
        if self.busy or not self.port:
            return
        if self.dlg_open:
            return
        if not self.firmware:
            self.alert("NO FIRMWARE", "No firmware loaded. Use Install from file.")
            return
        self.dialog(
            "INSTALL K0ZER0 PORT?",
            f"Install {self.firmware.short_version} by k0zer0 on the T-Embed at {self.port}.\n"
            "This replaces the firmware on the device."
            + ("\nClean install: the whole flash is erased first. The SD card is not touched."
               if self.erase else ""),
            ("CANCEL", "INSTALL"), lambda b: b == "INSTALL" and self._begin())

    def _begin(self):
        if self.busy or not self.port:
            return
        self.busy = True
        self.progress = 0
        self.tab = 0
        self.render()
        threading.Thread(target=self.worker, args=(self.port, self.erase), daemon=True).start()

    def run_esptool(self, args):
        self.q.put(("line", "esptool " + " ".join(args)))
        sink = LineSink(self.q)
        with redirect_stdout(sink), redirect_stderr(sink):
            try:
                esptool.main(args)
            except SystemExit as e:  # esptool's CLI exits with 0 on success
                if e.code not in (0, None):
                    raise RuntimeError(f"esptool exited with code {e.code}") from None

    def worker(self, port, erase):
        fw = self.firmware
        base = ["--chip", "esp32s3", "--port", port, "--before", "default-reset"]
        try:
            self.q.put(("status", "CONNECTING TO THE T-EMBED ..."))
            self.q.put(("phase", "check"))
            self.run_esptool(base + ["--after", "no-reset", "flash-id"])
            self.q.put(("status", "ERASING AND WRITING FIRMWARE ..." if erase
                        else "WRITING FIRMWARE ..."))
            self.q.put(("phase", "write"))
            write = ["-b", "921600"] + base + ["--after", "hard-reset", "write-flash"]
            write += [o.replace("_", "-") if o.startswith("--") else o for o in fw.options]
            if erase:
                write.append("--erase-all")
            for off, path in fw.parts:
                write += [hex(off), path]
            try:
                self.run_esptool(write)
            except (Exception, SystemExit) as e:
                self.q.put(("line", f"Fast write failed ({e}); retrying at 115200 baud"))
                self.q.put(("status", "RETRYING AT LOWER SPEED ..."))
                write[1] = "115200"
                self.run_esptool(write)
            self.q.put(("done", None))
        except (Exception, SystemExit) as e:
            msg = str(e) or e.__class__.__name__
            self.q.put(("line", traceback.format_exc().strip().splitlines()[-1]))
            self.q.put(("error", msg))

    def parse_device_info(self, line):
        for pat, key in ((r"Chip (?:type|is):?\s*(ESP32[-\w]*)", "CHIP"),
                         (r"MAC:\s*([0-9a-fA-F:]{17})", "MAC"),
                         (r"Detected flash size:\s*(\S+)", "FLASH")):
            m = re.search(pat, line)
            if m and self.info.get(key) != m.group(1).upper():
                self.info[key] = m.group(1).upper()
                if self.view == "device" and self.tab == 0:
                    self.draw_panel()

    def poll(self):
        redraw = False
        try:
            while True:
                kind, value = self.q.get_nowait()
                if kind == "line":
                    self.write_log(value)
                    self.parse_device_info(value)
                    if "Erasing flash" in value and self.busy:
                        self.set_status("ERASING FLASH (ABOUT 20 S) ...")
                    elif value.startswith("Writing at") and self.busy and                             not self.status.startswith("WRITING"):
                        self.set_status("WRITING FIRMWARE ...")
                    m = re.search(r"Writing at (0x[0-9a-fA-F]+)", value)
                    if m and self.phase == "write" and self.firmware:
                        done = self.firmware.written_before(int(m.group(1), 16))
                        if done is not None:
                            self.progress = min(99.0, 8 + 91.0 * done)
                            redraw = True
                    if "This chip is" in value or "Wrong chip" in value:
                        self.set_status("NOT AN ESP32-S3: THIS IS NOT A T-EMBED")
                elif kind == "phase":
                    self.phase = value
                    self.progress = {"check": 2, "write": 8}[value]
                    redraw = True
                elif kind == "status":
                    self.set_status(value)
                elif kind == "done":
                    self.busy = False
                    self.progress = 100
                    self.set_status("SUCCESS! T-EMBED IS RESTARTING")
                    self.render()
                    self.alert(
                        "SUCCESS!", "The T-Embed restarts into k0zer0 Unleashed by itself. "
                        "If the screen stays dark, unplug it and plug it back in.\n"
                        "Later updates: qFlipper > Install from file > the *-qflipper.tgz "
                        "from the release.")
                elif kind == "error":
                    self.busy = False
                    self.set_status("INSTALL FAILED. OPEN LOGS FOR DETAILS")
                    self.render()
                    self.alert(
                        "INSTALL FAILED", f"{value[:80]}\nUnplug the T-Embed, hold the wheel "
                        "button in, plug USB back in, release it and click INSTALL again. Use "
                        "a data cable, not a charge-only one.")
        except queue.Empty:
            pass
        if redraw and self.busy and self.view == "device":
            self.draw_action()
        self.root.after(100, self.poll)


def main():
    if sys.platform == "win32":
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
