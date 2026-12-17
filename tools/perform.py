#!/usr/bin/env python3
"""perform.py -- play a program as a person would, through VICE's binary
monitor: a joystick moved and keys typed at chosen passes of its main loop.

A program that is used, not watched, reads its input once a pass of its
main loop. This script starts VICE with its binary monitor listening and
connects to it; its first request stops the machine, which is then still
in the KERNAL's start-up (autostart waits DELAY seconds before it types
RUN, so that the monitor always stops the machine at the same clock, long
before the program runs; the script checks it). It sets a checkpoint at the
start of a pass, the address `at`, and lets the machine go. At every stop
there the monitor prints the stop with its clock in the log, as in every
chapter, and this script calls act(n, m): n is the pass, 0 for the first,
and m this script's link to the monitor. act may move the joystick (m.joy),
type a key (m.key) or read memory (m.mem); then the machine goes on.

What act does is what a person's hands would do: m.joy sets control port 2's
five lines through the I/O simulation device (-controlport2device 37, as in
tools/holdjoy.py), which the CIA reads as it reads a joystick; m.key puts one
PETSCII byte in the KERNAL's keyboard buffer at $0277 (the binary monitor's
Keyboard Feed: VICE copies it into the buffer at once if the buffer is
empty), where the KERNAL's GETIN finds it. Neither touches the program.

While a client is connected VICE waits for it at every stop, so the run is
as deterministic as any other: the machine is stopped while act decides,
and the photograph is still taken at the cycle limit (-exitscreenshot).

The binary monitor's requests: STX, API version 2, body length (4 bytes),
request id (4 bytes), command, body; a response: STX, version, length,
response type, error, request id (or $FFFFFFFF for an event), body.
"""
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

PORT = 6502                     # the same as holdjoy's: never two at once
JOYPORT_SET, KEYBOARD_FEED, MEM_GET, BANKS = 0xA2, 0x72, 0x01, 0x82
CHECKPOINT_SET, CPU_HISTORY, PING = 0x12, 0x86, 0x81
EXIT, STOPPED = 0xAA, 0x62
IDLE = 0x1F                     # the five lines high: nothing pressed
DELAY = 20                      # seconds before autostart types RUN: to connect
EARLY = 15 * 985248             # the clock by which the monitor must have stopped
BITS = {"up": 1, "down": 2, "left": 4, "right": 8, "fire": 16}


class Monitor:
    """the binary monitor, seen from this side"""

    def __init__(self, sock):
        self.sock, self.rid, self.buf, self.events = sock, 0, b"", []
        self.joy_value = IDLE
        self.banks = {}

    def _read(self):
        while len(self.buf) < 12:
            d = self.sock.recv(1 << 16)
            if not d:
                raise EOFError
            self.buf += d
        length, rtype, err, rid = struct.unpack("<IBBI", self.buf[2:12])
        while len(self.buf) < 12 + length:
            d = self.sock.recv(1 << 16)
            if not d:
                raise EOFError
            self.buf += d
        body, self.buf = self.buf[12:12 + length], self.buf[12 + length:]
        return rtype, err, rid, body

    def request(self, cmd, body=b""):
        self.rid += 1
        head = bytes([0x02, 0x02]) + struct.pack("<II", len(body), self.rid)
        self.sock.sendall(head + bytes([cmd]) + body)
        while True:
            rtype, err, rid, rbody = self._read()
            if rid == self.rid:
                if err:
                    raise RuntimeError(f"monitor command {cmd:#x}: {err:#x}")
                return rbody
            self.events.append((rtype, rbody))

    def next_stop(self):
        """wait for the machine to stop: the address it stopped at"""
        while True:
            if self.events:
                rtype, body = self.events.pop(0)
            else:
                rtype, _err, _rid, body = self._read()
            if rtype == STOPPED:
                return struct.unpack("<H", body[:2])[0]

    def stop_at(self, addr):
        """a checkpoint: stop when the processor is about to execute addr"""
        body = struct.pack("<HHBBBB", addr, addr, 1, 1, 4, 0)
        self.request(CHECKPOINT_SET, body)

    def go(self):
        self.request(EXIT)

    def joy(self, names=(), force=False):
        """control port 2: the directions and fire in `names` held"""
        value = IDLE & ~sum(BITS[n] for n in names)
        if force or value != self.joy_value:
            self.request(JOYPORT_SET, struct.pack("<HH", 1, value))
            self.joy_value = value

    def key(self, petscii):
        """one key typed: its PETSCII code into the KERNAL's buffer"""
        self.request(KEYBOARD_FEED, bytes([1, petscii]))

    def bank(self, name):
        if not self.banks:
            body = self.request(BANKS)
            count, at = struct.unpack("<H", body[:2])[0], 2
            for _ in range(count):
                size = body[at]
                num, nlen = struct.unpack("<HB", body[at + 1:at + 4])
                self.banks[body[at + 4:at + 4 + nlen].decode()] = num
                at += 1 + size
        return self.banks[name]

    def last(self):
        """the last instruction the processor executed, from VICE's CPU
        history: (the clock it started at, its opcode). An entry ends with its
        clock (8 bytes), the number of its bytes kept (1) and the bytes (4)"""
        body = self.request(CPU_HISTORY, struct.pack("<BI", 0, 1))
        end = 5 + body[4]
        return struct.unpack("<Q", body[end - 13:end - 5])[0], body[end - 4]

    def clock(self):
        return self.last()[0]

    def mem(self, first, last, bank="ram"):
        """the bytes first..last, as the bank shows them, without side effects"""
        ask = struct.pack("<BHHBH", 0, first, last, 0, self.bank(bank))
        body = self.request(MEM_GET, ask)
        n = struct.unpack("<H", body[:2])[0]
        return body[2:2 + n]


def run(prg, png, frames, at, act, standard="pal", borders="normal",
        extra=(), port=PORT, also=(), trace=None):
    """the run: act(n, m) at the start of each pass n; the photograph at the
    cycle limit, `frames` frames after power-on. `also`: more addresses to
    stop at, for their clocks, and nothing else. `trace`, a list: (address,
    clock, opcode) of every stop is appended to it: the clock and the opcode of
    the instruction before the stop, from the CPU's history (the log prints
    clocks too, but lines from other parts of VICE can cut into them).
    Returns VICE's log"""
    home = tempfile.mkdtemp(prefix="perform-")
    if os.path.exists(png):
        os.remove(png)
    opts = ["-binarymonitor", "-binarymonitoraddress", f"ip4://127.0.0.1:{port}",
            "-controlport2device", "37", "-autostart-delay", str(DELAY), *extra]
    cmd = vicecap.command(os.path.abspath(prg), os.path.abspath(png), standard,
                          borders, frames, vicecap.PALETTE, opts)
    env = dict(os.environ, HOME=home, XDG_CONFIG_HOME=home,
               XDG_CACHE_HOME=home, XDG_STATE_HOME=home, SDL_VIDEODRIVER="dummy")
    out = open(os.path.join(home, "vice.log"), "wb")
    vice = subprocess.Popen(cmd, env=env, stdout=out, stderr=subprocess.STDOUT)
    for _ in range(2000):
        try:
            sock = socket.create_connection(("127.0.0.1", port), timeout=60)
            break
        except OSError:
            time.sleep(0.005)
    else:
        vice.kill()
        sys.exit("the binary monitor did not answer")
    m = Monitor(sock)
    m.request(PING)                 # the first request stops the machine...
    m.events.clear()
    early = m.clock()               # ...which must still be starting
    if early >= EARLY:
        vice.kill()
        sys.exit(f"the monitor stopped the machine at clock {early}: too late")
    m.stop_at(at)
    for addr in also:
        m.stop_at(addr)
    m.joy(force=True)               # the device starts with every line low
    m.go()
    n = 0
    try:
        while True:
            pc = m.next_stop()
            if trace is not None:
                trace.append((pc,) + m.last())
            if pc == at:
                act(n, m)
                n += 1
            m.go()
    except (EOFError, ConnectionResetError):
        pass
    sock.close()
    vice.wait(timeout=300)
    out.close()
    log = open(os.path.join(home, "vice.log"), encoding="latin-1").read()
    open(os.path.splitext(png)[0] + ".log", "w").write(log)
    shutil.rmtree(home, ignore_errors=True)
    if "cycle limit reached" not in log or not os.path.exists(png):
        sys.exit(f"{prg}: VICE stopped before the cycle limit, or took no photo")
    return log
