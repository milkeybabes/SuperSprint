"""System 2 text placement shared by the game and offline examples."""

from struct import unpack_from


class AlphaText:
    def text(self, s, x, y, msg, colour="#eef4f7", big=False):
        for ch in msg:
            if ch != " ":
                if big:
                    base = 0x190A + 4 * (ord(ch) - 65)
                    for i, k in enumerate(self.b.sound_map[base : base + 4]):
                        s.blit(self.glyph(k, colour), (x + i % 2 * 16, y + i // 2 * 16))
                else:
                    k = ord(ch) + 153 + 7 * (ord(ch) <= 64)
                    s.blit(self.glyph(k, colour), (x, y))
            x += 32 if big else 16

    def message(self, s, index, colour="#eef4f7", big=False, at=None):
        # 9748 uses one character. 96E2 expands four codes through 990A.
        ptr = unpack_from("<H", self.pair, 0x7A6A + 2 * index)[0] + 0xA000
        xy = unpack_from("<H", self.pair, ptr)[0]
        end = ptr + 2
        while not self.pair[end] & 128:
            end += 1
        msg = "".join(chr(x & 127) for x in self.pair[ptr + 2 : end + 1])
        x, y = (
            (16 * at[0], 16 * at[1])
            if at is not None
            else (xy % 128 * 8, xy // 128 * 16)
        )
        self.text(s, x, y, msg, colour, big)

    def ink(self, group):
        from palette import colour

        return tuple(
            tuple(colour(w)) for w in unpack_from("<4H", self.pair, 0x4A88 + 8 * group)
        )
