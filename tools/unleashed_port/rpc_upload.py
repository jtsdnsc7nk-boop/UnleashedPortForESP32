#!/usr/bin/env python3
"""Upload files to the device's SD card over the Flipper RPC protocol and verify them.

qFlipper's uploads to this port have hung on large files and once silently corrupted a
file (see PORTING.md, "Bugs found: RPC storage writes"). This script writes in small
chunks, then asks the device for each file's MD5 and compares it with the local file,
retrying a file that doesn't match.

Usage (device in qFlipper mode, qFlipper itself closed so the port is free):
    python rpc_upload.py COM6 <local path> <remote path> [<local path> <remote path> ...]

A local directory is uploaded recursively into the remote directory (created as needed).
Example:
    python rpc_upload.py COM6 sdcard/dolphin/L3_Fireplace_128x64 /ext/dolphin/L3_Fireplace_128x64

Needs pyserial. Protobuf messages are encoded by hand (field numbers from
components/flipper_protobuf/*.pb.h), so no protobuf package is required.
"""
import hashlib
import os
import sys
import time

import serial

CHUNK = 512

# PB_Main field numbers
F_COMMAND_ID, F_STATUS, F_HAS_NEXT = 1, 2, 3
F_PING_REQ, F_PING_RESP = 5, 6
F_WRITE_REQ, F_MKDIR_REQ, F_MD5_REQ, F_MD5_RESP = 11, 13, 14, 15
STATUS_OK, STATUS_EXIST = 0, 6


def varint(n):
    out = bytearray()
    while True:
        b = n & 0x7F
        n >>= 7
        if n:
            out.append(b | 0x80)
        else:
            out.append(b)
            return bytes(out)


def field_varint(num, value):
    return varint(num << 3) + varint(value)


def field_bytes(num, data):
    if isinstance(data, str):
        data = data.encode()
    return varint((num << 3) | 2) + varint(len(data)) + data


def parse(buf):
    """Decode one protobuf message into {field: [values]} (varints and length-delimited only)."""
    fields, i = {}, 0
    while i < len(buf):
        key, i = read_varint(buf, i)
        num, wt = key >> 3, key & 7
        if wt == 0:
            val, i = read_varint(buf, i)
        elif wt == 2:
            ln, i = read_varint(buf, i)
            val, i = buf[i:i + ln], i + ln
        else:
            raise ValueError(f"unsupported wire type {wt}")
        fields.setdefault(num, []).append(val)
    return fields


def read_varint(buf, i):
    shift = result = 0
    while True:
        b = buf[i]
        i += 1
        result |= (b & 0x7F) << shift
        if not b & 0x80:
            return result, i
        shift += 7


class Rpc:
    def __init__(self, port):
        self.ser = serial.Serial(port, 230400, timeout=0.2, write_timeout=5)
        self.cid = 0
        self.ser.reset_input_buffer()
        self.ser.write(b"\r")
        time.sleep(0.3)
        self.ser.read(4096)
        self.ser.write(b"start_rpc_session\r")
        time.sleep(0.5)
        self.ser.read(4096)  # echo of the command line

    def send(self, payload, cid, has_next=False):
        msg = field_varint(F_COMMAND_ID, cid) + (field_varint(F_HAS_NEXT, 1) if has_next else b"") + payload
        self.ser.write(varint(len(msg)) + msg)

    def recv(self, timeout=10.0):
        deadline = time.time() + timeout
        raw = bytearray()
        while time.time() < deadline:
            b = self.ser.read(1)
            if not b:
                continue
            raw += b
            if not b[0] & 0x80:
                ln, _ = read_varint(raw, 0)
                body = bytearray()
                while len(body) < ln and time.time() < deadline:
                    body += self.ser.read(ln - len(body))
                if len(body) < ln:
                    break
                return parse(bytes(body))
        raise TimeoutError("no RPC response")

    def call(self, payload, timeout=10.0):
        self.cid += 1
        self.send(payload, self.cid)
        return self.wait(self.cid, timeout)

    def wait(self, cid, timeout=10.0):
        while True:
            resp = self.recv(timeout)
            if resp.get(F_COMMAND_ID, [0])[0] == cid:
                return resp

    def mkdir(self, path):
        resp = self.call(field_bytes(F_MKDIR_REQ, field_bytes(1, path)))
        st = resp.get(F_STATUS, [0])[0]
        if st not in (STATUS_OK, STATUS_EXIST):
            raise RuntimeError(f"mkdir {path}: status {st}")

    def write(self, path, data):
        self.cid += 1
        chunks = [data[i:i + CHUNK] for i in range(0, len(data), CHUNK)] or [b""]
        for n, chunk in enumerate(chunks):
            req = field_bytes(1, path) + field_bytes(2, field_bytes(4, chunk))
            self.send(field_bytes(F_WRITE_REQ, req), self.cid, has_next=n < len(chunks) - 1)
            time.sleep(0.01)
        resp = self.wait(self.cid, 30.0)
        st = resp.get(F_STATUS, [0])[0]
        if st != STATUS_OK:
            raise RuntimeError(f"write {path}: status {st}")

    def md5(self, path):
        resp = self.call(field_bytes(F_MD5_REQ, field_bytes(1, path)))
        inner = parse(resp[F_MD5_RESP][0]) if F_MD5_RESP in resp else {}
        return inner.get(1, [b""])[0].decode()


def upload_file(rpc, local, remote, retries=3):
    data = open(local, "rb").read()
    want = hashlib.md5(data).hexdigest()
    for attempt in range(1, retries + 1):
        rpc.write(remote, data)
        got = rpc.md5(remote)
        if got == want:
            print(f"OK   {remote} ({len(data)} B)")
            return True
        print(f"BAD  {remote}: md5 {got} != {want}, attempt {attempt}")
    return False


def main():
    if len(sys.argv) < 4 or len(sys.argv) % 2:
        sys.exit(__doc__)
    rpc = Rpc(sys.argv[1])
    failed = []
    pairs = list(zip(sys.argv[2::2], sys.argv[3::2]))
    for local, remote in pairs:
        if os.path.isdir(local):
            rpc.mkdir(remote)
            for root, dirs, files in os.walk(local):
                rel = os.path.relpath(root, local).replace("\\", "/")
                rdir = remote if rel == "." else f"{remote}/{rel}"
                for d in sorted(dirs):
                    rpc.mkdir(f"{rdir}/{d}")
                for f in sorted(files):
                    if not upload_file(rpc, os.path.join(root, f), f"{rdir}/{f}"):
                        failed.append(f"{rdir}/{f}")
        elif not upload_file(rpc, local, remote):
            failed.append(remote)
    print(f"{'FAILED: ' + ', '.join(failed) if failed else 'All files verified.'}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
