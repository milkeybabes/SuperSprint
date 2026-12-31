"""Bake examples from the live score writer without requiring a video driver."""

from types import SimpleNamespace
from alpha_text import AlphaText
from scoreboard import Scoreboard
from palette import program
import base64, struct, zlib


class Strip(AlphaText):
    def __init__(self, b):
        self.b = b
        self.pair = program(b.chip)

    def glyph(self, k, ink):
        return self.b.chip[118][16 * k : 16 * k + 16], ink

    def blit(self, glyph, pos):
        # Join the first 32 and last 16 scanlines for a compact illustration.
        data, ink = glyph
        x, y = (n // 2 for n in pos)
        if y >= 368:
            y -= 336
        for i, v in enumerate(data):
            for j in range(4):
                pen = ((v >> (3 - j)) & 1) + 2 * ((v >> (7 - j)) & 1)
                if pen:
                    offset = 4 * ((y + i // 2) * 512 + x + i % 2 * 4 + j)
                    self.raw[offset : offset + 4] = bytes((*ink[pen], 255))

    def picture(self, board, g):
        self.raw = bytearray(512 * 48 * 4)
        board.draw(self, self, g)

        def chunk(name, body):
            return (
                struct.pack(">I", len(body))
                + name
                + body
                + struct.pack(">I", zlib.crc32(name + body))
            )

        rows = b"".join(
            bytes(1) + self.raw[i : i + 2048] for i in range(0, len(self.raw), 2048)
        )
        png = (
            bytes.fromhex("89504e470d0a1a0a")
            + chunk(b"IHDR", struct.pack(">IIBBBBB", 512, 48, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(rows, 9))
            + chunk(b"IEND", b"")
        )
        return "data:image/png;base64," + base64.b64encode(png).decode()


def examples(b):
    strip = Strip(b)
    images = []
    for phase, drivers, waiting, credit in [
        (192, {0}, set(), 0),
        (0, {0}, set(), 0),
        (16, {0}, set(), 0),
        (0, {0}, set(), 1),
        (0, {0}, {1}, 0),
        (0, {0, 1, 2}, set(), 0),
    ]:
        seats = SimpleNamespace(
            racing=drivers, waiting=waiting, credit=lambda i: credit if i == 1 else 0
        )
        cars = [
            SimpleNamespace(laps=n, progress=p, player=i in drivers)
            for i, (n, p) in enumerate([(0, 2), (0, 3), (0, 4), (0, 6)])
        ]
        game = SimpleNamespace(
            course=0,
            p=SimpleNamespace(stations=seats, cars=cars),
            seats=seats,
            scores=[0, 10, 20, 40],
        )
        if len(drivers) == 3:
            game.scores = [1250, 310, 240, 160]
            for car, n in zip(cars, [2, 2, 1, 1]):
                car.laps = n
        board = Scoreboard()
        board.update(game, 0)
        board.update(game, phase)
        images.append(strip.picture(board, game))
    return images
