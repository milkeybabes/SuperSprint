"""Streaming, approximate YM2151 output for local listening. No event or audio export."""

from array import array
from math import sin, pi, exp, tanh
from sound import RATE, IRQ, ratio

SIZE = RATE * 2 // IRQ


def pitch(kc, kf):
    octave = (kc >> 4) & 7
    step = kc & 15
    return 440 * 2 ** (octave - 4 + (step - (step >> 2) - 8 + (kf >> 2) / 64) / 12)


def seconds(rate):
    return 0.002 * 2 ** ((31 - rate) * 0.48) if rate else 1e8


class Channel:
    def __init__(self, ch):
        self.ch = ch
        self.phase = [0.0] * 4
        self.gains = [0.0] * 4
        self.env = [0.0] * 4
        self.stage = [0] * 4
        self.key = 0
        self.last = 0.0
        self.level = 0.0
        self.bend = 0.0
        self.random = 12345

    def trigger(self, mask):
        for i in range(4):
            if mask & (1 << i):
                if not self.key & (1 << i):
                    self.phase[i] = 0.0
                    self.stage[i] = 1
            else:
                self.stage[i] = 0
        self.key = mask

    def envelope(self, i, op):
        _, tl, ar, dr, sr, sl = op
        v = self.env[i]
        state = self.stage[i]
        dt = SIZE / RATE
        if state == 1:
            v += (1 - v) * (1 - exp(-dt / seconds(ar & 31)))
            if v > 0.97:
                self.stage[i] = 2
        elif state == 2:
            target = 10 ** (-0.15 * (sl >> 4))
            v *= exp(-dt / seconds(dr & 31))
            if v <= target:
                self.stage[i] = 3
        elif state == 3:
            v *= exp(-dt / seconds(sr & 31))
        else:
            v *= exp(-dt / seconds(2 * (sl & 15) + 1))
        self.env[i] = v
        return v * 10 ** (-0.0375 * (tl & 127))

    def mix(self, r, pm, am, left, right, muted, engine=False):
        ch = self.ch
        route = r[32 + ch]
        alg = route & 7
        depth = r[56 + ch]
        self.bend = pm * (0, 3.4, 6.7, 13.5, 27, 55, 110, 220)[depth >> 4 & 7]
        freq = pitch(r[40 + ch], r[48 + ch]) * 2 ** (self.bend / 1200)
        if not self.key and max(self.env) < 0.0001:
            self.level = 0.0
            return
        steps = []
        gains = []
        for i in range(4):
            p = 64 + 8 * i + ch
            op = r[p : p + 192 : 32]
            steps.append(2 * pi * freq * ratio(op) / RATE)
            gain = self.envelope(i, op)
            if op[3] & 128:
                gain *= 10 ** (-am * (0, 0.12, 0.3, 0.6)[depth & 3])
            gains.append(gain)
        a, b, c, d = self.phase
        w, x, y, z = steps
        g, h, j, k = self.gains
        dg, dh, dj, dk = [(v - u) / SIZE for u, v in zip(self.gains, gains)]
        fb = (route >> 3) & 7
        feedback = (2 ** (fb - 4)) if fb else 0.0
        last = self.last
        peak = 0.0
        noise = ch == 7 and r[15] & 128
        l = route & 128 and not muted
        rr = route & 64 and not muted
        # The standalone engine study uses 8π radians of modulation. Keep
        # the driver pitch and pan bits, but give the motor audible harmonics
        # and a quieter feed on the opposite speaker in the desktop mix.
        depth_scale = 8 * pi if engine else 6
        left_gain = 1.0 if l else (0.75 if engine and rr else 0.0)
        right_gain = 1.0 if rr else (0.75 if engine and l else 0.0)
        for n in range(SIZE):
            a += w
            b += x
            c += y
            d += z
            g += dg
            h += dh
            j += dj
            k += dk
            m1 = g * sin(a + feedback * last)
            last = m1
            c1 = j * sin(c + (m1 * depth_scale if alg in (0, 3, 4, 5, 6) else 0))
            mod = (c1, m1 + c1, c1, 0, 0, m1, 0, 0)[alg]
            m2 = h * sin(b + depth_scale * mod)
            feed = (m2, m2, m1 + m2, c1 + m2, m2, m1, 0, 0)[alg]
            if noise:
                self.random = (1103515245 * self.random + 12345) & 0x7FFFFFFF
                c2 = k * (self.random / 1073741824 - 1)
            else:
                c2 = k * sin(d + depth_scale * feed)
            value = (
                c2
                + (c1 if alg >= 4 else 0)
                + (m2 if alg >= 5 else 0)
                + (m1 if alg == 7 else 0)
            )
            if left_gain:
                left[n] += value * left_gain
            if right_gain:
                right[n] += value * right_gain
            peak = max(peak, abs(value))
        self.phase = [v % (2 * pi) for v in (a, b, c, d)]
        self.gains = gains
        self.last = last
        self.level = peak


class OPM:
    def __init__(self):
        self.r = bytearray(256)
        self.channels = [Channel(i) for i in range(8)]
        self.phase = 0
        self.pm = self.am = 0
        self.seed = 17
        self.lfo = 0

    def render(self, writes, mute=0, engines=0):
        for reg, val in writes:
            self.r[reg] = val
            if reg == 8:
                self.channels[val & 7].trigger((val >> 3) & 15)
            if reg == 25:
                if val & 128:
                    self.pm = val & 127
                else:
                    self.am = val
            if reg == 1 and val & 2:
                self.phase = 0
        speed = self.r[24]
        hz = 3579545 / 2 ** (33 - (speed >> 4)) * (16 + (speed & 15))
        self.phase = (self.phase + hz * SIZE / RATE) % 1
        p = self.phase
        self.seed = (1664525 * self.seed + 1013904223) & 0xFFFFFFFF
        self.lfo = (
            1 - 2 * p,
            1 if p < 0.5 else -1,
            1 - 4 * abs(0.5 - p),
            self.seed / 2147483648 - 1,
        )[self.r[27] & 3]
        left = [0.0] * SIZE
        right = [0.0] * SIZE
        for c in self.channels:
            c.mix(
                self.r,
                self.lfo * self.pm / 127,
                (1 + self.lfo) * self.am / 254,
                left,
                right,
                mute & (1 << c.ch),
                engines & (1 << c.ch),
            )
        data = array("h")
        for l, r in zip(left, right):
            data.append(int(30000 * tanh(0.46 * l)))
            data.append(int(30000 * tanh(0.46 * r)))
        return data
