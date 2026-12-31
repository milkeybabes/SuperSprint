"""Super Sprint driving effects only. No music sequencer or CPU emulator."""

from array import array
from math import sin, pi, exp
from struct import unpack_from

RATE = 24000
# Nominal control clock. Kept separate from the audio sampling rate.
IRQ = 250


class SoundTables:
    def __init__(self, chips):
        self.rom = bytes(0x8000) + chips[419] + chips[420]
        self.engine = self.patch(0x42)
        self.rotor = self.patch(0x54)
        self.crash = self.patch(0x56)
        # $A345 and $A486 branch on the coarse part of the bend.
        self.up = [self.step(0xA346, i) for i in range(53)]
        self.down = [self.step(0xA487, i) for i in range(36)]

    def word(self, p):
        return unpack_from("<H", self.rom, p)[0]

    def step(self, base, i):
        p = self.word(base + 2 * i)
        assert self.rom[p] == 0xA7
        return (self.rom[p + 1] + 128) % 256 - 128

    def script(self, cmd):
        r = self.rom
        assert r[0x9B2D + cmd] == 7
        effect = r[0x9B99 + cmd]
        track = r[0x9C35 + effect]
        return self.word(0x9E0F + track * 2)

    def patch(self, cmd):
        p = self.script(cmd)
        assert self.rom[p] == 0x9D
        a = self.word(p + 1)
        return self.rom[a : a + 42]


class Motor:
    """The three pitch ranges in the 6502 effect at $A1E3."""

    def __init__(self, tables):
        self.t = tables
        self.bend = self.band = self.dip = 0
        self.command = 0x44
        self.wait = 0.12
        self.pending = 0

    @property
    def hz(self):
        # YM key code $1A at the start of player one's effect.
        return 55 * 2 ** (self.bend / 768)

    def update(self):
        r = self.t.rom
        band = self.band
        gas = self.command == 0x43
        if self.pending and not self.dip:
            self.band = self.pending
            self.pending = 0
            self.bend = r[(0, 0xA2AD, 0xA2E1)[self.band]] * 64
            return (10, 12)[band] / IRQ
        if not self.dip:
            index = self.bend // 64
            if gas:
                self.bend += self.t.up[index + (r[0xA344] if band == 2 else 0)]
            else:
                self.bend = max(0, self.bend + self.t.down[index])
            coarse = self.bend // 64
            if band < 2 and coarse > r[(0xA299, 0xA2CB)[band]]:
                self.dip = r[(0xA2A3, 0xA2D7)[band]]
                self.pending = band + 1
            elif band and coarse < r[(0, 0xA2BC, 0xA303)[band]]:
                self.band = 0
            if band == 2 and coarse > r[0xA2F0]:
                self.bend = r[0xA2FA] * 64 + r[0xA2FC]
        if self.dip:
            self.bend += self.t.down[self.bend // 64]
            self.dip -= 1
            return (10, 12)[band] / IRQ
        # Script tempo values at $A23B and $A260, normalised to IRQ time.
        return (
            960
            / r[((0xA23C, 0xA244, 0xA24C) if gas else (0xA261, 0xA269, 0xA271))[band]]
            / IRQ
        )

    def advance(self, dt):
        self.wait -= dt
        while self.wait <= 0:
            self.wait += self.update()


def ratio(op):
    # MUL 0 means half speed. Approximate fine detune in cents.
    mul = op[0] & 15
    dt = (op[0] >> 4) & 7
    coarse = (0, 600, 781, 950)[op[4] >> 6]
    return (mul or 0.5) * 2 ** ((coarse + (dt & 3) * (-3 if dt & 4 else 3)) / 1200)


class Voice:
    """A limited four-operator OPM model for algorithms 2 and 3."""

    def __init__(self, patch, hz, level, kind):
        self.kind = kind
        self.hz = hz
        self.level = level
        self.alg = patch[0] & 7
        assert self.alg in (2, 3)
        self.feedback = 2 * pi * 2 ** (((patch[0] >> 3) & 7) - 5)
        # Hardware register order is M1, M2, C1, C2.
        self.ops = [patch[i : i + 6] for i in (4, 10, 16, 22)]
        self.ratios = [ratio(o) * 2 * pi / RATE for o in self.ops]
        self.phase = [0.0] * 4
        self.last = self.prev = 0.0
        self.age = 0
        self.release = None
        self.seed = 123
        self.noise = 0
        self.gain = [0.0] * 4
        self.filtered = 0.0

    def envelope(self, j):
        # Approximate operator envelope. Rates are taken from the patch.
        op = self.ops[j]
        attack = op[2] & 31
        decay = op[3] & 31
        sustain = op[5] >> 4
        age = self.age / RATE
        rise = 1 - exp(-(age + 0.001) / (0.001 * 2 ** ((20 - attack) * 0.48)))
        loss = min(sustain * 3, age * 12 * 2 ** ((decay - 10) * 0.5)) if decay else 0
        if self.kind == "engine":
            loss = min(loss, 3)
        return rise * 10 ** (-(0.75 * op[1] + loss) / 20)

    def mix(self, out, start, n):
        # Interpolate levels within each control interval to avoid clicks.
        a, b, c, d = self.phase
        w, x, y, z = self.ratios
        old, prev = self.last, self.prev
        feedback = self.feedback
        g, h, j, k = self.gain
        dg, dh, dj, dk = [(self.envelope(i) - self.gain[i]) / n for i in range(4)]
        base = self.hz
        noise = self.noise
        seed = self.seed
        mod = 8 * pi
        level = self.level
        tail = self.release
        filt = self.filtered
        crash = self.kind == "crash"
        for i in range(start, start + n):
            if crash:
                # Random LFO in the crash patch. Approximate the depth and clock.
                if self.age % 13 == 0:
                    seed = (1664525 * seed + 1013904223) & 0xFFFFFFFF
                    noise = seed / 2147483648 - 1
                freq = base * (1 + 0.81 * noise)
            else:
                freq = base
            g += dg
            h += dh
            j += dj
            k += dk
            a += w * freq
            b += x * freq
            c += y * freq
            d += z * freq
            m1 = g * sin(a + feedback * (old + prev))
            prev, old = old, m1
            if self.alg == 2:
                c1 = j * sin(c)
                m2 = h * sin(b + mod * c1)
                value = k * sin(d + mod * (m1 + m2))
            else:
                c1 = j * sin(c + mod * m1)
                m2 = h * sin(b)
                value = k * sin(d + mod * (c1 + m2))
            if crash:
                value *= exp(-self.age / (RATE * 0.31))
            if tail is not None:
                level *= tail
            filt += 0.68 * (value - filt)
            out[i] += level * filt
            self.age += 1
        self.level = level
        self.filtered = filt
        self.phase = [a, b, c, d]
        self.gain = [g, h, j, k]
        self.last, self.prev = old, prev
        self.noise, self.seed = noise, seed


class SoundBoard:
    """Player one plus the shared crash and helicopter voices."""

    def __init__(self, tables):
        from pokey import Pair
        self.pokey = Pair(tables)
        self.t = tables
        self.motor = Motor(tables)
        self.engine = None
        self.effects = []
        self.previous = 0

    def send(self, cmd):
        if cmd == 0x42:
            self.motor = Motor(self.t)
            self.engine = Voice(self.t.engine, 55, 0.24, "engine")
        elif cmd in (0x43, 0x44):
            self.motor.command = cmd
        elif cmd == 0x47 and self.engine:
            self.engine.release = exp(-1 / (RATE * 0.012))
            self.effects.append(self.engine)
            self.engine = None
        elif cmd == 0x56:
            # Channels 2 and 0 key on at KC $25 and $39.
            self.effects = [v for v in self.effects if v.kind != "crash"]
            for hz in (87.307, 207.652):
                self.effects.append(Voice(self.t.crash, hz, 0.36, "crash"))
        elif cmd == 0x54:
            self.effects = [v for v in self.effects if v.kind != "rotor"]
            self.effects.append(Voice(self.t.rotor, 17.324, 0.38, "rotor"))
        elif cmd in (0x55, 0x57):
            for v in self.effects:
                if cmd == 0x55 and v.kind == "rotor":
                    v.release = exp(-1 / (RATE * 0.20))
                if cmd == 0x57 and v.kind == "crash":
                    v.release = exp(-1 / (RATE * 0.018))

        else:
            self.pokey.seq.send(cmd)

    def render(self, size):
        out = [0.0] * size
        for i in range(0, size, 96):
            n = min(size - i, 96)
            if self.engine:
                self.motor.advance(n / RATE)
                self.engine.hz = self.motor.hz
                self.engine.mix(out, i, n)
            for v in self.effects:
                v.mix(out, i, n)
            self.effects = [
                v
                for v in self.effects
                if v.level > 0.0004 and (v.kind != "crash" or v.age < RATE * 1.28)
            ]
        self.pokey.mix(out)
        data = array("h")
        for value in out:
            self.previous += 0.004 * (value - self.previous)
            data.append(max(-32767, min(32767, int((value - self.previous) * 28500))))
        return data
