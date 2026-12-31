"""System 2 RGBI and the T-11 palette loaders. Addresses use hexadecimal."""

from struct import unpack_from

# Four colour bits feed a nonlinear ladder. Intensity zero blanks the output.
# Component levels and resistor weights follow MAME's atarisy2_v.cpp.
LEVEL = (0, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 14, 15, 15)
GAIN = (0,) + tuple(
    115 + sum(w for k, w in enumerate((9, 17, 37, 78)) if n & (1 << k))
    for n in range(1, 16)
)


def colour(word):
    gain = GAIN[word & 15]
    return bytes(LEVEL[word >> s & 15] * gain >> 4 for s in (12, 8, 4))


def program(chips):
    pair = bytearray(65536)
    pair[::2], pair[1::2] = chips[329], chips[325]
    return pair


def track_pens(chips, slot):
    # BE94 loads page 0, then 9434 and 944E patch two circuits.
    words = list(unpack_from("<64H", program(chips), 0x46C8))
    if slot == 1:
        words[5], words[10], words[11] = 0x87AF, 0x2131, 0xA00F
    elif slot == 7:
        words[38], words[45] = 0xD90F, 0xF10F
    return b"".join(map(colour, words))


def object_pens(pair, seat, *, human=True, demo=False, wheel=False, fixed=None):
    # BF1C reverses each 16-entry group on the bus. The sprite decoder
    # retains the uninverted ROM bits, so index the original table directly.
    if wheel:
        words = list(unpack_from("<16H", pair, 0x4548))
        for addr, pen in ((0x7C22, 13), (0x7C28, 1)):
            words[pen] = unpack_from("<H", fixed, addr + seat * 2)[0]
    else:
        words = list(unpack_from("<16H", pair, 0x44C8 + seat * 32))
        # 6102..61B2. The body and trim are independent pairs.
        words[7:9] = (
            unpack_from("<2H", pair, 0xFF3C + seat * 4)
            if human or demo
            else (0x777F, 0x444F)
        )
        words[10:12] = unpack_from(
            "<2H", pair, (0xFF4C if human else 0xFF5C) + seat * 4
        )
    # The first ROM supplies the high two bits of the pen.
    return [tuple(colour(words[(k >> 2) | ((k & 3) << 2)])) for k in range(16)]


def wheel_pixels(chips, pair, fixed, seat, heading):
    # CA56 places the origin at (216,248). 68D0 and 6D32 count backwards.
    from hazards import sprite

    pens = object_pens(pair, seat, wheel=True, fixed=fixed)
    for x, y, k in sprite(chips, pair, 0x539A + 2 * (31 - heading)):
        yield 216 + x, 248 + y, pens[k]
