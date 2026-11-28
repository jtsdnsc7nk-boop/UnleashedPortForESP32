#!/usr/bin/env python3
"""Make an Unleashed Sub-GHz protocol decode-only.

Usage: strip_encoder.py <proto.c> <proto.h> <func> [<func> ...]

Deletes the named function definitions (with the comment block right above
each), the encoder struct and its layout assert, and the encoder prototypes in
the header. Replaces the SubGhzProtocolEncoder table with NULLs and removes
SubGhzProtocolFlag_Send, the same shape the port's other receive-only
protocols (TPMS, weather) use. The transmitter checks encoder->alloc and
refuses to send.

Used for rolling-code protocols whose encoders advance the counter of a
captured remote (Belkorn, Prastel): see PORTING.md, "Decode-only protocols".
"""
import re
import sys


def find_block_end(text, start):
    depth = 0
    i = text.index("{", start)
    while i < len(text):
        c = text[i]
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return i + 1
        i += 1
    raise ValueError("unbalanced braces")


def leading_comment_start(text, pos):
    # Walk back over blank lines and one /* ... */ or // comment block.
    head = text[:pos].rstrip()
    if head.endswith("*/"):
        c = head.rfind("/*")
        return c if c >= 0 else pos
    lines = head.split("\n")
    n = len(lines)
    while n and lines[n - 1].lstrip().startswith("//"):
        n -= 1
    if n < len(lines):
        return len("\n".join(lines[:n])) + (1 if n else 0)
    return pos


def remove_function(text, name):
    # No "(" or "=" before the name, so call sites like "if(!name(x)) {" never match.
    m = re.search(r"^[^\n;{}(=]*\b" + re.escape(name) + r"\s*\([^;{]*\)\s*\{", text, re.M)
    if not m:
        raise SystemExit(f"function not found: {name}")
    start = text.rfind("\n", 0, m.start()) + 1
    # Signature may be split over two lines ("static void\n    name(")
    prev_line_start = text.rfind("\n", 0, start - 1) + 1
    prev = text[prev_line_start:start].strip()
    if prev and not prev.endswith((";", "}", "*/")) and not prev.startswith(("#", "//")):
        start = prev_line_start
    start = leading_comment_start(text, start)
    end = find_block_end(text, m.end() - 1)
    while end < len(text) and text[end] == "\n":
        end += 1
    return text[:start] + text[end:]


def main():
    c_path, h_path, *funcs = sys.argv[1:]
    with open(c_path, encoding="utf-8") as f:
        c = f.read()
    with open(h_path, encoding="utf-8") as f:
        h = f.read()

    for fn in funcs:
        c = remove_function(c, fn)

    # Encoder instance struct + layout assert.
    c = re.sub(r"struct SubGhzProtocolEncoder\w+ \{.*?\};\n(SUBGHZ_ASSERT_ENCODER_\w+\(\w+\);\n)?\n?",
               "", c, flags=re.S)
    # Encoder vtable -> NULLs.
    c = re.sub(r"(const SubGhzProtocolEncoder \w+_encoder = )\{.*?\};",
               r"\1{\n    .alloc = NULL,\n    .free = NULL,\n\n    .deserialize = NULL,\n"
               r"    .stop = NULL,\n    .yield = NULL,\n};", c, flags=re.S)
    # Drop the Send capability.
    c = re.sub(r"\s*\|\s*SubGhzProtocolFlag_Send\b", "", c)
    c = re.sub(r"SubGhzProtocolFlag_Send\s*\|\s*", "", c)

    # Header: encoder typedef + encoder prototypes (with their doc comments).
    h = re.sub(r"typedef struct SubGhzProtocolEncoder\w+ SubGhzProtocolEncoder\w+;\n", "", h)
    h = re.sub(r"(/\*\*(?:(?!\*/).)*\*/\s*)?[^\n;]*\n?\s*subghz_protocol_encoder_\w+\([^;]*\);\n\n?",
               "", h, flags=re.S)
    h = re.sub(r"(/\*\*(?:(?!\*/).)*\*/\s*)?bool subghz_protocol_\w+_create_data\([^;]*\);\n\n?",
               "", h, flags=re.S)

    note = ("/* ESP32 port: decode-only. The Unleashed encoder (counter-advancing\n"
            " * re-transmission of a captured rolling-code remote) was removed on\n"
            " * purpose; see PORTING.md. Decoding, Save and Load are unchanged. */\n")
    c = note + c
    with open(c_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(c)
    with open(h_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(h)


if __name__ == "__main__":
    main()
