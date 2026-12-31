"""Screen directories for bank 0 and bank 8, expanded at 93C2."""

from struct import unpack_from
from palette import colour


def tiles(pair, screen):
    # Offsets in words. Bank 1 or 9 holds the overflow characters.
    extra, directory, blocks = (0, 0x6E0, 0x4A0) if screen >= 22 else (0x2000, 0x240, 0)
    side = {19: 2, 20: 0, 21: 1, 22: 0, 23: 1, 24: 2}[screen]
    grid = [0] * 3072

    def word(n):
        return unpack_from("<H", pair, n * 2)[0]

    for region in range(12):
        entry = word(extra + directory + side * 12 + region)
        for part in range(16):
            q = word(extra + blocks + (entry & 2047) * 16 + part)
            start = extra + (0x4000 if q < 256 else 0) + 16 * (q & 255)
            x = region % 4 * 16 + part % 4 * 4
            y = region // 4 * 16 + part // 4 * 4
            for k in range(16):
                grid[(y + k // 4) * 64 + x + k % 4] = word(start + k) | (entry & 0xF800)
    return grid


def bitmap(b, screen, order=(2, 3, 0, 1), ranking=None, highlight=None, humans=(0,)):
    pair = bytearray(65536)
    pair[::2], pair[1::2] = b.chip[329], b.chip[325]
    grid = tiles(pair, screen)
    page = {19: 1, 20: 1, 21: 2, 22: 4, 23: 5, 24: 6}[screen]
    pal = list(unpack_from("<64H", pair, 0x46C8 + page * 128))
    if highlight is not None:
        k = 16 * b.sound_map[0x7BF0 + highlight] + b.sound_map[0x7BF8 + highlight]
        pal[k : k + 2] = [0xF008, 0xF00F]
        if not highlight:
            pal[26:28] = [0xF008, 0xF00F]
    if ranking is not None:
        for rank, car in enumerate(ranking):
            base = 0x4A48 if car in humans else 0x4A68
            pal[rank * 16 + 2 : rank * 16 + 6] = unpack_from(
                "<4H", pair, base + car * 8
            )
    pens = list(map(colour, pal))
    a, c = b.chip[101], b.chip[104]
    cache = {}
    out = bytearray()
    for y in range(384):
        for tile in grid[y // 8 * 64 : y // 8 * 64 + 64]:
            key = tile, y % 8
            if key not in cache:
                data = bytearray()
                off = (screen < 22) * 32768 + 16 * (tile & 2047) + 2 * (y % 8)
                for i in (off, off + 1):
                    for shift in (3, 2, 1, 0):
                        bits = [
                            (v >> shift) & 1 for v in (a[i], a[i] >> 4, c[i], c[i] >> 4)
                        ]
                        pen = sum(v << j for v, j in zip(bits, order))
                        data.extend(pens[((tile >> 11) & 3) * 16 + pen])
                cache[key] = data
            out.extend(cache[key])
    return bytes(out)


def lesson(b):
    """Bake the data for the offline lesson with the same scoreboard as the game."""
    from championship import Record, Tables, standings
    import base64, struct, zlib

    t = Tables(b)

    def picture(page, heading=None, **opts):
        def chunk(k, v):
            return (
                struct.pack(">I", len(v)) + k + v + struct.pack(">I", zlib.crc32(k + v))
            )

        rgb = bitmap(b, page, **opts)
        if heading is not None:
            from palette import wheel_pixels, program

            rgb = bytearray(rgb)
            for x, y, ink in wheel_pixels(
                b.chip, program(b.chip), b.sound_map, 0, heading
            ):
                offset = 3 * (512 * y + x)
                rgb[offset : offset + 3] = bytes(ink)
        data = b"".join(bytes(1) + rgb[i : i + 1536] for i in range(0, len(rgb), 1536))
        head = struct.pack(">IIBBBBB", 512, 384, 8, 2, 0, 0, 0)
        png = (
            bytes.fromhex("89504e470d0a1a0a")
            + chunk(b"IHDR", head)
            + chunk(b"IDAT", zlib.compress(data, 9))
            + chunk(b"IEND", b"")
        )
        return "data:image/png;base64," + base64.b64encode(png).decode()

    from records import factory, decode

    data = factory(b)
    idle = dict(
        pics=[picture(21), picture(24)],
        rows=[decode(data[i : i + 4]) for i in range(0, 120, 4)],
    )
    finishes = []
    for progress in range(59, 63):
        records = [
            Record(progress=k, time=340, best=76) for k in (progress, 62, 61, 60)
        ]
        rows = standings(t, 2, records)
        finishes.append(picture(23, ranking=[r.car for r in rows]))
    return dict(
        idle=idle,
        dial=list(t.dial),
        slots=list(t.slots),
        next=list(t.next),
        average=list(t.average),
        best=list(t.best),
        place=t.place,
        maps=[picture(22, heading=i, highlight=t.dial[i]) for i in range(32)],
        finishes=finishes,
        shop=picture(19),
    )
