#!/usr/bin/env python3
"""holdjoy.py -- photograph a program with a joystick held from power-on.

    python3 holdjoy.py PROGRAM.prg OUT.png --joy2 fire,up [--frames N] [--ntsc]
    python3 holdjoy.py PROGRAM.prg OUT.png --joy1 left

--joy2 and --joy1 name what is held in ports 2 and 1: up, down, left, right
and fire, separated by commas.

VICE starts stopped (-initbreak reset) with its binary monitor listening;
this script connects, sets the port through the monitor's Joyport Set
command, and lets the machine go. Until VICE stops at its cycle limit, no
one touches the port again, so the photograph is as deterministic as any
other: the joystick was held before the first cycle ran.

The binary monitor's requests: STX, API version 2, body length (4 bytes),
request id (4 bytes), command, body. Joyport Set is $a2 with the port
(2 bytes) and the value (2 bytes); Exit is $aa.

capture() takes more options for VICE in `more`: chapter 16 gives it the
monitor commands that save the memory and trace the program's steps. The
script lets go of the binary monitor before the machine runs: while a
client is connected, VICE waits for it at every stop of those commands.
"""
import argparse
import os
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vicecap

BITS = {"up": 1, "down": 2, "left": 4, "right": 8, "fire": 16}
# the I/O simulation device takes the levels of the five lines, as the CIA
# reads them: 1 is a line left high (not pressed), 0 a line pulled low
IDLE = 0x1F


def request(sock, rid, cmd, body=b""):
    sock.sendall(bytes([0x02, 0x02]) + struct.pack("<II", len(body), rid)
                 + bytes([cmd]) + body)


def responses(sock, until_id, timeout=20.0):
    """read responses until the one that answers request `until_id`"""
    sock.settimeout(timeout)
    buf = b""
    while True:
        while len(buf) < 12:
            buf += sock.recv(65536)
        length, rtype, err, rid = struct.unpack("<IBBI", buf[2:12])
        while len(buf) < 12 + length:
            buf += sock.recv(65536)
        buf = buf[12 + length:]
        if rid == until_id:
            return rtype, err


def capture(prg, png, joy2=(), joy1=(), standard="pal", borders="normal",
            frames=vicecap.START_FRAMES, palette=vicecap.PALETTE, port=6502, more=()):
    home = tempfile.mkdtemp(prefix="holdjoy-")
    if os.path.exists(png):
        os.remove(png)
    extra = ["-binarymonitor", "-binarymonitoraddress", f"ip4://127.0.0.1:{port}",
             "-initbreak", "reset",
             # the monitor's Joyport Set drives the port's "I/O simulation"
             # device (37); with an ordinary joystick plugged in it does nothing
             "-controlport1device", "37", "-controlport2device", "37", *more]
    cmd = vicecap.command(os.path.abspath(prg), os.path.abspath(png), standard,
                          borders, frames, palette, extra)
    env = dict(os.environ, HOME=home, XDG_CONFIG_HOME=home,
               XDG_CACHE_HOME=home, XDG_STATE_HOME=home, SDL_VIDEODRIVER="dummy")
    vice = subprocess.Popen(cmd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    for _ in range(100):                     # wait for the monitor to listen
        try:
            sock = socket.create_connection(("127.0.0.1", port), timeout=1)
            break
        except OSError:
            time.sleep(0.1)
    else:
        vice.kill()
        sys.exit("the binary monitor did not answer")
    rid = 1
    for portno, names in ((1, joy2), (0, joy1)):
        value = IDLE & ~sum(BITS[n] for n in names)
        request(sock, rid, 0xA2, struct.pack("<HH", portno, value))
        rtype, err = responses(sock, rid)
        if err:
            vice.kill()
            sys.exit(f"Joyport Set refused: error {err:#x}")
        rid += 1
    request(sock, rid, 0xAA)                 # Exit: the machine runs
    responses(sock, rid)
    sock.close()                             # before the run: while a client is
    out, _ = vice.communicate(timeout=300)   # connected, every stop waits for it
    log = out.decode("latin-1")
    open(os.path.splitext(png)[0] + ".log", "w").write(log)
    shutil.rmtree(home, ignore_errors=True)
    if "cycle limit reached" not in log or not os.path.exists(png):
        sys.exit(f"{prg}: VICE stopped before the cycle limit, or wrote no photograph")
    return png


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("prg")
    ap.add_argument("png")
    ap.add_argument("--joy2", default="")
    ap.add_argument("--joy1", default="")
    ap.add_argument("--ntsc", action="store_true")
    ap.add_argument("--frames", type=int, default=vicecap.START_FRAMES)
    a = ap.parse_args()
    split = lambda s: [x for x in s.split(",") if x]
    capture(a.prg, a.png, split(a.joy2), split(a.joy1), "ntsc" if a.ntsc else "pal",
            frames=a.frames)
    print(a.png)


if __name__ == "__main__":
    main()
