"""Driving effects for the two System 2 POKEYs. Addresses are sound CPU addresses."""

from sound import RATE, IRQ

START = (0x46, 0x4C, 0x52, 0x61, 0x63, 0x65, 0x67, 0x68, 0x69, 0x6A, 0x6B)
CLOCK = 1789772
STEP = RATE // IRQ


def steps(r, p, width, count):
    """$8999 and $8A65. Expand only the finite runs used by these effects."""
    while count:
        n = min(count, r[p])
        if not n or r[p] == 255:
            raise ValueError(f"Unexpected envelope at ${p:04X}")
        delta = int.from_bytes(r[p + 1 : p + width + 1], "little", signed=True)
        for _ in range(n):
            yield delta
        count -= n
        p += width + 1


class Track:
    def __init__(self, t, cmd, index):
        r = t.rom
        self.cmd = cmd
        self.address = p = t.word(0x9E0F + 2 * index)
        self.mode = 0
        # Script subset shared by the selected effects. The AB/A9/B0
        # prefix on the short bursts is skipped for isolated playback.
        if r[p] == 0xAB:
            p += 6
        if r[p] == 0x8B:
            self.mode = r[p + 1]
            p += 2
        assert (
            r[p] == 0x87
            and r[p + 3] == 0x86
            and r[p + 6 : p + 11] == bytes.fromhex("900082008a")
        )
        self.control = r[p + 11]
        self.remaining = 2 * r[p + 13]
        self.pitch = steps(r, t.word(p + 4), 2, self.remaining)
        self.volume = steps(r, t.word(p + 1), 1, self.remaining)
        self.acc = self.level = 0

    def advance(self):
        # $89F4..$8A4D. Three left shifts, retain the fraction.
        self.acc = (self.acc + 8 * next(self.pitch)) & 0xFFFFFF
        # $8ABC..$8B0A. Signed saturating add, then shift three places.
        self.level = max(-128, min(127, self.level + next(self.volume)))
        self.remaining -= 1
        return (self.acc >> 8) & 255, self.control | max(0, self.level >> 3)


class Sequencer:
    def __init__(self, t):
        self.tables = t
        self.voices = {}
        self.bank = 1
        self.reg = [bytearray(8) + b"\x78" for _ in range(2)]
        self.scratch = self.high = 0

    def send(self, cmd):
        r = self.tables.rom
        if cmd in (0x62, 0x64, 0x66):
            self.voices = {
                k: v for k, v in self.voices.items() if v.cmd != r[0x9B99 + cmd]
            }
        elif cmd in START:
            if any(v.cmd == cmd for v in self.voices.values()):
                return
            # $8309 and $85E4. One request may start four tracks.
            i = r[0x9C35 + r[0x9B99 + cmd]]
            while i:
                self.voices[r[0x9D51 + i]] = Track(self.tables, cmd, i)
                i = r[0x9F8B + i]

    def tick(self):
        # $8CC2 and $8DBC. Run channels 3/4 before 1/2.
        bank = self.bank
        self.bank ^= 1
        regs = self.reg[bank]
        mode = 0
        for off, joined in ((2, 0x28), (0, 0x50)):
            even = bank * 4 + off
            if even not in self.voices and even + 1 not in self.voices:
                mode |= joined
                regs[off * 2 : off * 2 + 4] = bytes((self.scratch, 0, self.high, 0))
                continue
            for k in (even + 1, even):
                j = 2 * (k % 4)
                v = self.voices.get(k)
                if v is None:
                    regs[j : j + 2] = bytes((self.high if k % 2 else self.scratch, 0))
                elif v.remaining:
                    self.scratch, regs[j + 1] = v.advance()
                    regs[j] = self.scratch
                    if k % 2:
                        self.high = self.scratch
                    elif even + 1 not in self.voices:
                        self.high = v.acc >> 16
                    mode |= v.mode
                else:
                    self.high = self.scratch = regs[j] = regs[j + 1] = 0
                    del self.voices[k]
        regs[8] = mode
        return bank, regs


def polynomial():
    """One repeat of a 17-stage shift register, sampled on counter expiry."""
    state = 0x1FFFF
    bits = bytearray()
    for _ in range(state):
        bits.append(state & 1)
        state = (state >> 1) | (((state ^ (state >> 5)) & 1) << 16)
    assert state == 0x1FFFF
    return bits


NOISE = polynomial()


class Chip:
    """Event-based approximation of the modes exercised here, not a full POKEY."""

    def __init__(self):
        self.time = 0
        self.next = [0] * 4
        self.output = [0] * 4
        self.sampled = [0, 0]

    def mix(self, regs, out, offset, n, bypass, skids=0):
        mode = regs[8]
        active = []
        for k in range(4):
            control = regs[2 * k + 1]
            volume = control & 15
            if skids & (1 << k):
                volume *= 2
            if not volume and not (k >= 2 and mode & (4 >> (k - 2)) and not bypass):
                self.next[k] = self.time
                continue
            divisor = regs[2 * k]
            if k % 2 and mode & (16 if k == 1 else 8):
                period = divisor * 256 + regs[2 * k - 2] + 7
            elif k % 2 == 0 and mode & (64 if k == 0 else 32):
                period = divisor + 4
            else:
                period = (divisor + 1) * 28
            active.append((k, period * RATE, control, volume))
        end = self.time + CLOCK * n
        if active:
            # Times have units of 1/RATE master clocks. Events within one
            # PCM sample are resolved in channel order.
            due = self.next
            state = self.output
            held = self.sampled
            for j in range(offset, offset + n):
                self.time += CLOCK
                for k, period, ctl, vol in active:
                    if due[k] < self.time - period:
                        due[k] = self.time - CLOCK
                    while due[k] < self.time:
                        if ctl & 32:
                            state[k] ^= 1
                        elif vol:
                            state[k] = NOISE[(due[k] // RATE) % 131071]
                        if k >= 2 and mode & (4 >> (k - 2)) and not bypass:
                            held[k - 2] = state[k - 2]
                        due[k] += period
                value = 0
                for k, _, _, vol in active:
                    bit = state[k]
                    if k < 2 and mode & (4 >> k) and not bypass:
                        bit ^= held[k]
                    value += vol if bit else -vol
                out[j] += value * 0.013
        self.time = end


class Pair:
    def __init__(self, t, bypass=False):
        self.seq = Sequencer(t)
        self.chips = Chip(), Chip()
        self.bypass = bypass
        self.left = 0

    def mix(self, out, boost_skids=False):
        i = 0
        while i < len(out):
            if not self.left:
                self.seq.tick()
                self.left = STEP
            n = min(self.left, len(out) - i)
            mask = 0
            if boost_skids:
                for channel, voice in self.seq.voices.items():
                    if voice.cmd in (0x61, 0x63, 0x65):
                        mask |= 1 << channel
            for bank, (chip, regs) in enumerate(zip(self.chips, self.seq.reg)):
                chip.mix(regs, out, i, n, self.bypass, mask >> (4 * bank))
            i += n
            self.left -= n
