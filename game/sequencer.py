"""Native translation of the timed YM path for the atlas exercises.

The program data below is a new test fixture. The ROM supplies timing,
pitch conversion and channel allocation tables, never a soundtrack stream.
"""

from dataclasses import dataclass, field

# Four operator records in hardware order. Zero level correction in this test.
PATCH = bytes(
    [0xC3, 0, 0, 0] + [1, 32, 31, 8, 0, 5] * 3 + [1, 10, 31, 8, 0, 5] + [0] * 14
)
PATCH_ADDR = 0x4F00
CUES = (0x28, *range(0x2A, 0x3B, 2), 0x3F, 0x40, 0x41)
STYLES = {"Regular": 0, "Detached": 0x10, "Dotted": 0x40, "Joined": 0x80}
TEMPOS = (96, 160)


def allocation(t, cmd):
    """$8309, $8577 and $85E4. Inspect track headers only."""
    if cmd not in CUES:
        raise ValueError(cmd)
    r = t.rom
    e = r[0x9B99 + cmd]
    i = r[0x9C35 + e]
    tracks = []
    while i:
        if len(tracks) >= 8:
            raise ValueError("Invalid track chain")
        tracks.append((i, r[0x9D51 + i] - 8, r[0x9C93 + i]))
        i = r[0x9F8B + i]
    return tracks


def exercise(ch, style, tempo):
    """Repeated single chord, three sounding channels, five timed rests."""
    a = 0x4000 + ch * 0x100
    note = (50, 54, 57, 0, 0, 0, 0, 0)[ch]
    # Two calls to a two-event phrase. The zero pair returns or ends.
    parts = {
        a: bytes(
            [0x9D, 0, 0x4F, 0x80, tempo, 0x8E, 2, 0x8D, 0x20, a >> 8, 0x8F, 0, 0, 0]
        ),
        a + 32: bytes([note, 4 | STYLES[style], note, 4, 0, 0]),
        PATCH_ADDR: PATCH,
    }
    return a, parts


@dataclass
class Track:
    tables: object
    ch: int
    pc: int
    ram: dict
    step: int = 16
    due: int = 0
    gate: int = 0
    shift: int = 0
    prev: int = 0
    pitch: int = 0
    held: bool = False
    done: bool = False
    stack: list = field(default_factory=list)
    loops: list = field(default_factory=list)
    events: list = field(default_factory=list)
    writes: list = field(default_factory=list)
    patch: bytes = PATCH

    def write(self, reg, value):
        self.writes.append((reg, value))

    def key(self, on):
        self.held = on
        self.write(8, self.ch | (0x78 if on else 0))

    def load_patch(self, address):
        # $94E4..$95C1. Key off, four global bytes, then four groups of six.
        self.patch = p = bytes(self.ram[address + i] for i in range(28))
        self.key(False)
        for j in range(4):
            self.write(0x20 + 8 * j + self.ch, p[j])
        for op in range(4):
            for j in range(6):
                self.write(0x40 + 8 * op + 32 * j + self.ch, p[4 + 6 * op + j])

    def fetch(self):
        # $86D9, $8FE9. Most instructions consume two bytes.
        for _ in range(64):
            pc = self.pc
            code, arg = self.ram[pc], self.ram[pc + 1]
            self.events.append(pc)
            self.pc += 2
            if code < 128:
                if arg:
                    return code, arg
                if not self.stack:
                    self.done = True
                    return None
                self.pc = self.stack.pop()
            elif code == 0x80:
                self.step = arg >> 2
            elif code == 0x81:
                self.step = (self.step + arg) & 255
            elif code == 0x84:
                self.shift = arg
            elif code == 0x85:
                self.shift = (self.shift + arg) & 255
            elif code in (0x8D, 0x9D):
                ptr = arg + 256 * self.ram[self.pc]
                self.pc += 1
                if code == 0x9D:
                    self.load_patch(ptr)
                else:
                    self.stack.append(self.pc)
                    self.pc = ptr
            elif code == 0x8E:
                self.loops.append((self.pc, arg or 256))
            elif code == 0x8F:
                start, n = self.loops.pop()
                if n > 1:
                    self.loops.append((start, n - 1))
                    self.pc = start
            else:
                raise ValueError(f"Unsupported study instruction ${code:02X}")
        raise ValueError("No timed event")

    def tick(self):
        """$8644. Subtract the previous tempo before fetching any new commands."""
        self.events = []
        self.writes = []
        if self.done:
            return
        self.due -= self.step
        release = attack = False
        if self.due < 0:
            event = self.fetch()
            if event is None:
                release = True
            else:
                note, flags = event
                # $8814. Preserve negative overshoot across event boundaries.
                length = self.tables.word(0x9A10 + 2 * (flags & 15))
                self.due += length + (length // 2 if flags & 64 else 0)
                if flags & 128:
                    self.gate = 0x7F00 | (self.gate & 255)
                else:
                    self.gate = (self.due - 2 * self.step) & 65535
                    if flags & 48 == 16:
                        self.gate >>= 1
                self.pitch = (note + self.shift) & 255 if note else 0
                attack = not (self.prev & 128)
                self.prev = flags
        else:
            self.gate -= self.step
            if self.gate < 0:
                self.gate = 0x7F00 | (self.gate & 255)
                release = True
        # $8E42..$8F8F. This fixture uses no bend or level corrections.
        c = self.ch
        for i in (0, 2, 3):
            self.write(0x20 + i * 8 + c, self.patch[i])
        if release:
            self.key(False)
        if self.events and self.pitch and not self.done:
            self.write(0x28 + c, self.tables.rom[0x98AA + self.pitch])
            for j in range(3, -1, -1):
                self.write(0x60 + 8 * j + c, self.patch[5 + 6 * j])
            if attack:
                self.key(True)


def tracks(t, style, tempo):
    voices = {}
    for _, ch, _ in allocation(t, 0x28):
        pc, parts = exercise(ch, style, tempo)
        ram = {a + i: v for a, data in parts.items() for i, v in enumerate(data)}
        voices[ch] = Track(t, ch, pc, ram)
    return [voices[i] for i in reversed(range(8))]
