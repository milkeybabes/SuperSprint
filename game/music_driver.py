"""Native FM command interpreter for local playback of the supplied System 2 sound ROMs."""

from local_data import load_data


def read_rom(path):
    chips, _ = load_data(path)
    parts = [chips[419], chips[420]]
    if any(len(p) != 16384 for p in parts):
        raise ValueError("Expected two 16 KB sound ROMs")
    return bytes(32768) + b"".join(parts)


def clock_track(m, x):
    """$8644. A borrow into a negative high byte expires a split counter."""
    step = m[0x510 + x]
    for base in (0x2A0, 0x2D0):
        lo = base + x
        hi = lo + 24
        value = m[lo] - step
        m[lo] = value & 255
        if value < 0:
            m[hi] = (m[hi] - 1) & 255
            if m[hi] & 128:
                if base == 0x2A0:
                    return 0x86D9
                m[hi] = 127
                m[0x707] = 1
                return 0x8673
    return 0x8682


def free_frames(m, x):
    """$82D4. Unwind both the loop and phrase stacks onto the common free list."""
    for table in (0x5E8, 0x5D0):
        while m[table + x]:
            item = m[table + x]
            addr = 0x80B + 4 * (item - 1)
            m[table + x], m[addr], m[20] = m[addr], m[20], item


def insert(m, head, slot):
    """$85AB. Links store slot+1. A zero link ends the chain."""
    prev = head
    while m[0x6C0 + prev]:
        old = m[0x6C0 + prev] - 1
        priority = m[0x348 + old] | 1
        if priority < m[0x348 + slot]:
            prev = old
            continue
        if priority == m[0x348 + slot]:
            free_frames(m, old)
            m[0x348 + old] = 0
            m[0x6C0 + slot] = m[0x6C0 + old]
        else:
            m[0x6C0 + slot] = old + 1
        break
    else:
        m[0x6C0 + slot] = 0
    m[0x6C0 + prev] = slot + 1
    return prev


def glide(m, x):
    """$8C29. Approach zero from either sign without crossing it."""
    if m[0x588 + x] and not m[0] & 6:
        delta = m[0x5A0 + x] + 256 * m[0x5B8 + x]
        if delta >= 32768:
            delta -= 65536
        step = 2 * m[0x588 + x]
        delta = max(0, delta - step) if delta >= 0 else min(0, delta + step)
        m[0x5A0 + x] = delta & 255
        m[0x5B8 + x] = (delta >> 8) & 255


def modulation(m, x):
    """$8B2B..$8BCC. Return a signed change or None if no whole step is due."""
    rate = m[0x648 + x] + 256 * m[0x660 + x]
    m[0x0E], m[0x0F] = rate & 255, rate >> 8
    if m[0x4F8 + x]:
        index = m[17] & 15
    else:
        index = 10
        m[0x480 + x], m[0x498 + x] = m[0x9A24], m[0x9A25]
    step = m[0x9A30 + index]
    left = m[0x618 + x] + 256 * m[0x630 + x]
    if step == 255:
        if left < 256:
            m[0x618 + x] = 255
        else:
            m[0x630 + x] -= 1
        return rate >> 8
    left = max(0, left - step)
    m[0x618 + x], m[0x630 + x] = left & 255, left >> 8
    if rate & 32768:
        rate -= 65536
    rate >>= min(8, 9 - step.bit_length())
    whole, m[0x678 + x] = divmod(abs(rate) + m[0x678 + x], 256)
    return ((-whole if rate < 0 else whole) & 255) if whole else None


def change_level(m, x, amount):
    """$96C6. A set mask bit leaves a modulator untouched."""
    delta = ((128 - amount) & 255) - 128
    mask = m[0x9749 + (m[0x438 + x] & 7)]
    m[17] = x
    m[14] = delta & 255
    m[15] = (mask << 4) & 255
    for i in range(4):
        if not mask & (128 >> i):
            addr = 0x3C0 + x + 24 * i
            m[addr] = min(127, max(0, m[addr] + delta))


def chain(m, ch):
    link = m[0x6E0 + ch]
    while link:
        x = link - 1
        yield x
        link = m[0x6C0 + x]


def signed(v):
    return (v + 128) % 256 - 128


def word(m, p):
    return m[p] + 256 * m[p + 1]


def pair(m, p):
    return m[p] + 256 * m[p + 24]


def store(m, p, value):
    m[p] = value & 255
    m[p + 24] = (value >> 8) & 255


class Driver:
    """The FM side of the player. One update covers two sound interrupts."""

    def __init__(self, rom):
        self.m = m = bytearray(rom)
        m[0] = 8
        # $14 heads the free list. The 190th record at $0AFF ends it.
        m[20] = 1
        for j in range(189):
            m[0x80B + j * 4] = j + 2
        self.pending = []
        self.writes = []
        self.immediate = []
        self.stats = {}  # executed driver commands by type, without event data
        self.count = 0

    def command(self, n):
        """$8309, $8368, $83AE. Start, stop, fade or change a parameter."""
        m = self.m
        if not 0 <= n < 108:
            raise ValueError(n)
        handler = m[0x9B2D + n]
        arg = m[0x9B99 + n]
        if n == 5:
            # 81C7 resets the free list and the channel heads. Leave the
            # script variables and the operator registers intact.
            m[20] = 1
            for j in range(190):
                m[0x80B + 4 * j] = j + 2 if j < 189 else 0
            m[0x224:0x227] = bytes(3)
            m[0x6C0:0x6E8] = bytes(40)
            for base in (0x348, 0x270, 0x288, 0x3A8, 0x570):
                m[base : base + 24] = bytes(24)
            m[2] &= 253
            self.immediate.extend((8, ch) for ch in range(7, -1, -1))
        elif handler == 7:
            if not m[0x9C64 + arg] and any(
                m[0x348 + i] and m[0x228 + i] == arg for i in range(24)
            ):
                return
            track = m[0x9C35 + arg]
            while track:
                if not self.allocate(track, arg):
                    break
                track = m[0x9F8B + track]
        elif handler in (5, 9):
            effect = m[0x9B99 + arg]
            for x in range(24):
                if m[0x228 + x] == effect:
                    if handler == 9:
                        self.fade(x)
                    else:
                        m[0x228 + x] = 255
        elif handler in (1, 2):
            p = 24 + (m[0xA049 + arg] & 15)
            m[p] = (m[0xA053 + arg] + (m[p] if handler == 2 else 0)) & 255
        elif handler == 0:
            m[19] = arg * 4 & 255
        else:
            raise ValueError(f"Not an FM player request ${n:02X}")

    def fade(self, x):
        m = self.m
        store(m, 0x618 + x, 512)
        store(m, 0x648 + x, 0xD000)
        m[0x678 + x] = 0
        m[0x228 + x] = 254

    def allocate(self, track, effect):
        """$84D1. Reuse the highest free slot, or the channel's weakest entry."""
        m = self.m
        head = 24 + m[0x9D51 + track]
        if not 32 <= head <= 39:
            raise ValueError("Use the POKEY sequencer for this request")
        priority = (m[0x9C93 + track] * 4 + 1) & 255
        x = next((i for i in reversed(range(24)) if not m[0x348 + i]), None)
        if x is None:
            x = m[0x6C0 + head] - 1
            if x < 0 or m[0x348 + x] > priority:
                return False
            m[0x6C0 + head] = m[0x6C0 + x]
        for base in (
            0x390,
            0x6C0,
            0x528,
            0x2A0,
            0x2B8,
            0x588,
            0x600,
            0x5A0,
            0x5B8,
            0x5D0,
            0x5E8,
            0x2D0,
            0x2E8,
            0x300,
            0x618,
            0x630,
            0x690,
            0x6A8,
            0x558,
            0x540,
            0x480,
            0x4F8,
            0x420,
            0x468,
            0x360,
        ):
            m[base + x] = 0
        for base, value in (
            (0x3A8, 7),
            (0x510, 16),
            (0x570, 160),
            (0x378, 255),
            (0x348, priority),
            (0x228, effect),
        ):
            m[base + x] = value
        store(m, 0x3C0 + x, 0x97E2)
        store(m, 0x3F0 + x, 0x97E2)
        store(m, 0x240 + x, word(m, 0x9E0F + 2 * track))
        insert(m, head, x)
        return True

    def push(self, x, loop, pc):
        """$82A1. Each frame uses four bytes and a one-based free list."""
        m = self.m
        idx = m[20]
        if not idx:
            return False
        p = 0x80B + 4 * (idx - 1)
        head = (0x5E8 if loop else 0x5D0) + x
        m[20], m[p], m[head] = m[p], m[head], idx
        m[p + 1] = pc & 255
        m[p + 2] = pc >> 8
        if loop:
            m[p + 3] = m[0x600 + x]
        return True

    def pop(self, x, loop):
        m = self.m
        head = (0x5E8 if loop else 0x5D0) + x
        p = 0x80B + 4 * (m[head] - 1)
        m[head], m[p], m[20] = m[p], m[20], m[head]
        if loop:
            m[0x600 + x] = m[p + 3]
        return word(m, p + 1)

    def write(self, reg, value, shadow=True):
        self.writes.append((reg, value))
        if shadow:
            self.m[0x70B + reg] = value

    def patch(self, x, address):
        """$94E4. Cache levels even when another sound owns the channel."""
        m = self.m
        store(m, 0x450 + x, address)
        m[0x438 + x] = m[address]
        m[0x3A8 + x] = m[address + 2]
        m[0x743 + self.ch] = m[address + 3]
        self.restore_levels(x)
        if self.front:
            self.upload(x)

    def restore_levels(self, x):
        m = self.m
        p = pair(m, 0x450 + x)
        for i in range(4):
            m[0x3C0 + x + 24 * i] = m[p + 5 + 6 * i]

    def upload(self, x):
        """$953E. Silence, four channel bytes, then six per operator."""
        m = self.m
        p = pair(m, 0x450 + x)
        store(m, 0x378 + x, p + 28)
        self.write(8, self.ch)
        for j in range(4):
            self.write(32 + self.ch + 8 * j, m[p + j])
        for op in range(4):
            for j in range(6):
                self.write(64 + self.ch + 8 * op + 32 * j, m[p + 4 + 6 * op + j])

    def level(self, x, amount, absolute):
        m = self.m
        if absolute:
            self.restore_levels(x)
            amount = m[0x9739 + (amount & 15)]
        change_level(m, x, amount)

    def param(self, x, index, value, relative):
        """Level, tempo, transpose, expression, fine pitch or signed pitch change."""
        m = self.m
        if index == 0:
            self.level(x, value, not relative)
        elif index == 1:
            m[0x510 + x] = ((m[0x510 + x] + value) & 255) if relative else value >> 2
        elif index == 2:
            m[0x528 + x] = ((m[0x528 + x] + value) & 255) if relative else value
        elif index == 3:
            v = signed(m[0x420 + x]) + signed(-value)
            m[0x420 + x] = (min(127, max(-128, v)) if relative else -value) & 255
        elif index == 4:
            m[0x3A8 + x] = (value << 2) & 255
        elif index == 5:
            v = m[0x3A8 + x] + 4 * signed(value)
            m[0x3A8 + x] = v & 255
            m[0x528 + x] = (m[0x528 + x] + (v >> 8)) & 255

    def variable(self, x, k):
        m = self.m
        if k == 0:
            return 0
        if k < 5:
            return m[(0, 0x510, 0x528, 0x420, 0x3A8)[k] + x]
        if k == 5:
            return m[0x180A]
        return m[18 + k] if k < 22 else m[0x6A8 + x]

    def fetch(self, x):
        """$86D9 / $8FE9. Interpret sound commands until a timed event."""
        m = self.m
        pc = pair(m, 0x240 + x)
        for _ in range(2048):
            op, arg = m[pc], m[pc + 1]
            pc += 2
            if op < 128:
                if arg:
                    store(m, 0x240 + x, pc)
                    return op, arg
                if not m[0x5D0 + x]:
                    store(m, 0x240 + x, pc)
                    return None
                pc = self.pop(x, False)
                continue
            self.stats[op] = self.stats.get(op, 0) + 1
            if op in (0x8D, 0x99, 0x9D, 0x9E, 0x9F, 0xA4):
                ptr = arg + 256 * m[pc]
                pc += 1
            if op <= 0x85:
                if op in (0x82, 0x83) and m[0x228 + x] == 254:
                    store(m, 0x240 + x, pc)
                    return False
                self.param(x, (1, 1, 0, 0, 2, 2)[op - 128], arg, op & 1)
            elif op == 0x89:
                m[0x558 + x] = arg
                m[0x540 + x] = 0
            elif op == 0x88:
                store(m, 0x2A0 + x, 0)
                if m[0x540 + x] == 255:
                    m[0x540 + x] = 0
                else:
                    group = m[0x558 + x]
                    m[0x540 + x] = group
                    others = [i for i in range(24) if m[0x558 + i] == group]
                    if any(m[0x348 + i] and m[0x540 + i] != group for i in others):
                        store(m, 0x240 + x, pc - 2)
                        return False
                    for i in others:
                        m[0x540 + i] = 255
                    m[0x540 + x] = 0
            # Phrase call, counted loop and loop end use separate stacks.
            elif op == 0x8C:
                m[0x588 + x] = arg
            elif op == 0x8D:
                if self.push(x, False, pc):
                    pc = ptr
            elif op == 0x8E:
                if self.push(x, True, pc):
                    m[0x600 + x] = arg
            elif op == 0x8F:
                if m[0x5E8 + x]:
                    m[0x600 + x] = (m[0x600 + x] - 1) & 255
                    if m[0x600 + x]:
                        pc = word(m, 0x80C + 4 * (m[0x5E8 + x] - 1))
                    else:
                        self.pop(x, True)
            elif op == 0x96:
                self.pending.append(arg)
            elif op == 0x97:
                self.fade(x)
            elif op == 0x99:
                pc = ptr
            elif op == 0x9D:
                if m[0x228 + x] == 254:
                    m[0x228 + x] = 255
                    store(m, 0x240 + x, pc)
                    return False
                self.patch(x, ptr)
                # $9542 returns with carry clear for a covered voice. Resume next pass.
                if not self.front:
                    store(m, 0x240 + x, pc)
                    return False
            elif op in (0x9E, 0x9F):
                if self.front:
                    if op == 0x9E:
                        for j, k in enumerate((24, 25, 25, 27)):
                            self.write(k, m[ptr + 36 + j])
                        self.write(1, 0, False)
                        m[0x70C] = m[ptr + 40]
                    else:
                        self.write(15, m[ptr + 41])
                elif op == 0x9E:
                    self.write(1, 0, False)
                    m[0x70C] = m[ptr + 36]
            elif op == 0xA0:
                if self.front:
                    m[0x438 + x] = (m[0x438 + x] & 63) | ((arg & 3) << 6)
            elif op == 0xA1:
                self.level(x, arg, False)
            elif op in (0xA2, 0xA3):
                self.param(x, 3, arg, op != 0xA2)
            elif op == 0xA4:
                store(m, 0x618 + x, (arg >> 3) * 256)
                store(m, 0x648 + x, (ptr & 0xFF00) | ((arg << 5) & 255))
                m[0x678 + x] = 0
            elif op == 0xA6:
                self.param(x, 4, arg, False)
            elif op == 0xA7:
                self.param(x, 5, arg, True)
            elif op == 0xA8:
                m[0x4F8 + x] = arg
            elif 0xA9 <= op <= 0xBA:
                acc = m[0x690 + x]
                if op in (0xAE, 0xAF):
                    pc = word(m, pc - 1 + 2 * acc)
                    if op == 0xAF:
                        m[0x690 + x] = m[0x6A8 + x] = (acc + 1) & 255
                elif op in (0xB0, 0xB1):
                    if arg < 5:
                        self.param(
                            x, 5 if op == 0xB1 and arg == 4 else arg, acc, op == 0xB1
                        )
                    elif op == 0xB0 and 6 <= arg < 22:
                        m[18 + arg] = acc
                elif op in (0xB9, 0xBA):
                    m[0x6A8 + x] = (
                        acc - (self.variable(x, arg) if op == 0xB9 else arg)
                    ) & 255
                elif 0xB5 <= op <= 0xB8:
                    v = self.variable(x, arg)
                    pc = (
                        word(m, pc)
                        if (v == 0, v != 0, v < 128, v >= 128)[op - 0xB5]
                        else pc + 2
                    )
                else:
                    if op == 0xB2:
                        v = self.variable(x, arg)
                    elif op == 0xB3:
                        v = acc >> (arg & 7)
                    elif op == 0xB4:
                        v = acc << (arg & 7)
                    else:
                        v = (acc + arg, acc - arg, acc & arg, acc | arg, acc ^ arg)[
                            op - 0xA9
                        ]
                    m[0x690 + x] = m[0x6A8 + x] = v & 255
            elif op not in (0x92, 0x93, 0x94, 0x95, 0x98, 0x9A, 0xA5):
                raise ValueError(f"Unexpected FM instruction ${op:02X} at ${pc-2:04X}")
        raise ValueError("Unterminated control sequence")

    def modulate(self, x):
        m = self.m
        delta = modulation(m, x)
        if delta is not None:
            self.level(x, delta, False)
        return delta is not None

    def prepare(self, x, flags):
        """$8BD6. Prepare the pitch fraction and operator level scratch bytes."""
        m = self.m
        if self.front:
            m[0x707] |= 2 | (flags & 48)
            for i in range(4):
                m[0x76B + self.ch + 8 * i] = m[0x3C0 + x + 24 * i]
            p = pair(m, 0x378 + x)
            m[0x706] = m[0x420 + x]
            for i in range(1, 8):
                m[0x6FE + i] = m[p + i]
        glide(m, x)
        if self.front:
            lo = m[0x5A0 + x]
            hi = m[0x5B8 + x]
            if hi & 128:
                hi -= 1
                lo = (-lo) & 255
            fine = m[0x3A8 + x] + lo
            m[0x73B + self.ch] = fine & 252
            if m[0x6F1]:
                m[0x6F1] = (m[0x6F1] + hi + (fine >> 8)) & 255

    def note(self, x, n, flags):
        """$8709 / $8814. The old duration flags control the next attack."""
        m = self.m
        pitch = (n + m[0x528 + x]) & 255 if n else 0
        prev = m[0x300 + x]
        store(
            m,
            0x5A0 + x,
            (
                (m[0x270 + x] - pitch) * 256
                if pitch and prev & 128 and m[0x588 + x]
                else 0
            ),
        )
        m[0x270 + x] = pitch
        if self.front:
            m[0x6F1] = pitch
            m[0x72B + self.ch] = m[0x438 + x]
        duration = word(m, 0x9A10 + 2 * (flags & 15))
        remaining = (
            pair(m, 0x2A0 + x) + duration + (duration // 2 if flags & 64 else 0)
        ) & 65535
        store(m, 0x2A0 + x, remaining)
        if flags & 128:
            m[0x2E8 + x] = 127
        else:
            gate = (remaining - 2 * m[0x510 + x]) & 65535
            store(m, 0x2D0 + x, gate // 2 if flags & 48 == 16 else gate)
        if not prev & 128:
            m[0x360 + x] = (flags & 56) * 2
            m[0x707] = 4
        if pair(m, 0x618 + x):
            m[17] = flags
            self.modulate(x)
        elif m[0x228 + x] == 254:
            m[0x228 + x] = 255
            return False
        self.prepare(x, flags)
        m[0x300 + x] = flags
        return True

    def advance(self, x):
        m = self.m
        if not m[0x348 + x] or m[0x228 + x] == 255:
            return False
        m[0x707] = 0
        state = clock_track(m, x)
        if state == 0x86D9:
            event = self.fetch(x)
            if event is False:
                return True
            if event is None:
                return False
            return self.note(x, *event)
        refresh = False
        if not m[0x4F8 + x]:
            if pair(m, 0x618 + x):
                t = pair(m, 0x480 + x) - m[0x510 + x]
                store(m, 0x480 + x, t)
                if t < 0:
                    refresh = self.modulate(x)
            elif m[0x228 + x] == 254:
                m[0x228 + x] = 255
                return False
        if (refresh or m[0x588 + x] and not m[0] & 6) and m[0x270 + x]:
            m[0x6F1] = m[0x270 + x]
            self.prepare(x, m[0x300 + x])
        return True

    def finish(self, x, prev):
        """$87C9. Retire a request and reload the newly audible instrument."""
        m = self.m
        for base in (0x348, 0x3A8, 0x300, 0x618, 0x630):
            m[base + x] = 0
        m[0x6F1] = 0
        m[0x707] = 1
        free_frames(m, x)
        m[0x6C0 + prev] = m[0x6C0 + x]
        if self.front and prev < 24:
            self.upload(prev)

    def levels(self, kc, flags):
        """$8EB8..$8F7A. Two table corrections followed by saturation."""
        m = self.m
        ch = self.ch
        mask = m[0x9749 + (m[0x72B + ch] & 7)]
        v = signed(m[0x706]) - m[0x9A0C + (flags >> 4)]
        mag = min(127, abs(v)) * 2
        for i in (3, 2, 1, 0):
            a, b = m[0x6FE + 2 * i : 0x700 + 2 * i]
            curve = m[0xDEBF + (kc | a)]
            adjust = m[0x990C + (curve & 240) + (b >> 4)]
            gain = m[0x990C + (mag & 240) + (b & 15)]
            if not mask & (16 << i):
                gain = (gain * 2) & 255
            reg = 96 + 8 * i + ch
            base = (m[0x70B + reg] + adjust) & 255
            total = base + signed(-gain if v < 0 else gain)
            self.write(reg, 127 if base >= 128 else min(127, max(0, total)), False)

    def output(self):
        """$8E42. Ordinary refresh, key release, pitch, levels and attack."""
        m = self.m
        for base in (32, 48, 56):
            r = base + self.ch
            self.write(r, m[0x70B + r], False)
        flags = m[0x707]
        if flags & 1:
            self.write(8, self.ch, False)
        if flags & 2 and m[0x6F1]:
            kc = m[0x98AA + m[0x6F1]]
            self.write(40 + self.ch, kc)
            self.levels(kc, flags)
            if flags & 4:
                self.write(8, self.ch | 120)

    def update(self):
        """$81B3 / $8F96. Update every linked request in channel order 7 to 0."""
        m = self.m
        m[0] = (m[0] + 2) & 255
        self.count += 1
        self.writes, self.immediate = self.immediate, []
        for ch in range(7, -1, -1):
            self.ch = ch
            prev = 32 + ch
            link = m[0x6C0 + prev]
            if not link:
                continue
            m[0x6F1] = 0
            while link:
                x = link - 1
                link = m[0x6C0 + x]
                self.front = not link
                if self.advance(x):
                    prev = x
                else:
                    self.finish(x, prev)
            self.output()
        while self.pending:
            self.command(self.pending.pop(0))
        return self.writes

    def owners(self):
        return [
            tuple(
                (self.m[0x228 + x], self.m[0x348 + x] >> 2) for x in chain(self.m, ch)
            )
            for ch in range(8)
        ]


def diagrams(board):
    """Use the same native routines for the atlas, without running the sound CPU."""
    r = bytes(32768) + board.chip[419] + board.chip[420]
    m = bytearray(r)
    levels = []
    for alg in range(8):
        m[0x438] = alg
        ops = []
        for amount in range(-40, 41):
            initial = [40, 32, 24, 16]
            for i, k in enumerate(initial):
                m[0x3C0 + 24 * i] = k
            change_level(m, 0, amount)
            ops.append([m[0x3C0 + 24 * i] for i in range(4)])
        levels.append(ops)
    slides = []
    for sign in (1, -1):
        for rate in range(1, 65):
            start = sign * 256
            m[0x588] = rate
            m[0x5A0] = 0
            m[0x5B8] = sign & 255
            trace = [start]
            for _ in range(32):
                glide(m, 0)
                trace.append(((m[0x5B8] * 256 + m[0x5A0] + 32768) % 65536) - 32768)
            slides.append(trace)
    return dict(slides=slides, levels=levels, masks=list(r[0x9749:0x9751]))


def stack_study(board):
    """Use only the new chord exercise. Observe slot links, not musical events."""
    from sequencer import allocation, exercise
    from sound import SoundTables

    t = SoundTables(board.chip)
    d = Driver(t.rom)
    m = d.m
    for idx, ch, _ in allocation(t, 0x28):
        pc, parts = exercise(ch, "Regular", 96)
        for address, block in parts.items():
            m[address : address + len(block)] = block
        ptr = 0x9E0F + idx * 2
        m[ptr : ptr + 2] = pc.to_bytes(2, "little")
    d.command(0x28)
    x = next(chain(m, 0))

    def capture(tick):
        ids = []
        link = m[20]
        while link:
            ids.append(link)
            link = m[0x80B + 4 * (link - 1)]
        return dict(
            tick=tick,
            free=len(ids),
            head=m[20],
            slot=x,
            loop=m[0x5E8 + x],
            call=m[0x5D0 + x],
            count=m[0x600 + x],
            pc=pair(m, 0x240 + x),
            active=sum(bool(v) for v in m[0x348:0x360]),
        )

    rows = [capture(-1)]
    for i in range(161):
        d.update()
        if i % 40 == 0:
            rows.append(capture(i))
    return rows
