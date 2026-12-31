"""T-11 bank 0C and the score service on the 6502. Scores here count tens."""

from pathlib import Path
from struct import pack, unpack
from tempfile import NamedTemporaryFile


def encode(score, name):
    # E7A6, E6DD. The first ROL shifts two bits into the first letter.
    word = 0
    for c in name.ljust(3)[:3]:
        word = word * 32 + (ord(c) - 65 if "A" <= c <= "Z" else 31)
    return pack(">HH", score, word)


def decode(row):
    score, word = unpack(">HH", row)

    def letter(n):
        return chr(65 + n) if n < 26 else " "

    return score, "".join(letter((word >> k) & 31) for k in (10, 5, 0))


def factory(board):
    # E9D9 reads five-byte records starting at EAC0 in the sound program.
    rom = board.chip[419] + board.chip[420]
    return b"".join(
        encode(
            int.from_bytes(rom[i : i + 2], "big"), rom[i + 2 : i + 5].decode("ascii")
        )
        for i in range(0x6AC0, 0x6B56, 5)
    )


class Scores:
    def __init__(self, b, path=None):
        self.path = Path(path) if path else None
        self.warning = ""
        self.data = getattr(b, "score_seed", None) or factory(b)
        if self.path:
            try:
                data = self.path.read_bytes()
                if len(data) != 120:
                    raise ValueError("Expected 120 bytes")
                self.data = data
            except FileNotFoundError:
                pass
            except (OSError, ValueError):
                self.warning = "Unreadable file • RAM only"
                self.path = None

    def rows(self):
        # E718. Scan from the end towards slot 1, with slot 0 as candidate.
        # A strict comparison matters for equal scores in different slots.
        work = [decode(self.data[i : i + 4]) for i in range(0, 120, 4)]
        result = []
        for _ in range(30):
            best = 0
            for i in range(29, 0, -1):
                if work[i][0] > work[best][0]:
                    best = i
            result.append(work[best])
            work[best] = (0, "AAA")
        return result

    def rank(self, score):
        # 5776 returns C8 on failure. 5802 compares the byte offset to 0190.
        for i, (old, _) in enumerate(self.rows()):
            if old < score:
                return i
        return 200

    def submit(self, score, name):
        if self.rank(score) * 5 >= 400:
            return False
        # E69B updates one physical record. Never write into the ROM archive.
        low = 0
        for i in range(116, 0, -4):
            if self.data[i : i + 2] < self.data[low : low + 2]:
                low = i
        self.data = self.data[:low] + encode(score, name) + self.data[low + 4 :]
        if self.path:
            try:
                with NamedTemporaryFile(dir=self.path.parent, delete=False) as f:
                    f.write(self.data)
                Path(f.name).replace(self.path)
            except OSError:
                self.warning = "Save failed • RAM only"
                self.path = None
        return True


class Entry:
    """58C8..5A58. The cabinet keeps one movement count for each direction."""

    def __init__(self, score, rank):
        self.score, self.rank = score, rank
        self.left = self.right = 0
        self.choice = 0
        self.held = False
        self.name = ""

    @property
    def letter(self):
        return "ABCDEFGHIJKLMNOPQRSTUVWXYZ←"[self.choice]

    def step(self, wheel, pedal, start):
        if wheel < 0:
            self.right += 1
            if self.right > 6:
                self.right = 0
                self.choice = (self.choice + 1) % 27
        elif wheel > 0:
            self.left += 1
            if self.left > 6:
                self.left = 0
                self.choice = (self.choice - 1) % 27
        if not (start or pedal):
            self.held = False
        if self.held or not (start or pedal > 25):
            return None
        self.held = True
        if self.choice == 26:
            if self.name:
                self.name = self.name[:-1]
                self.choice = 0
            return "erase"
        self.name += self.letter
        return "done" if len(self.name) == 3 else "letter"
