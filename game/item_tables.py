"""One atlas entry per pair of ROM coordinate arrays. No game state needed."""
def item_tables(board):
    from hazards import sprite
    from hazard_view import PENS
    from gates import PENS as post_pens

    pair = board.gate_tables.pair
    h = board.hazards
    cones = h.cones
    def item(name, bank, x, y, count, bias, frames, pens, note):
        start = 0xA000 if bank == 12 else 0
        return dict(name=name, bank=bank, x=x, y=y, count=count, bias=bias,
                    xs=list(pair[start+x:start+x+8*count]),
                    ys=list(pair[start+y:start+y+8*count]), frames=frames,
                    pens=pens, note=note)
    def pictures(start, count):
        return [sprite(board.chip, pair, start+2*n) for n in range(count)]

    return [
        item('Spanner', 9, 0x4AC8, 0x4B08, 8, 31, h.art[3], PENS[3],
             'Eight sites are available. In a solo race the leader completing lap two starts the request. Try changing the clock by one, then by eight. Selecting a site directly lets you inspect it without waiting for the draw.'),
        item('Traffic cones', 9, 0x51D8, 0x5200, 5, 32, cones.art,
             ['#'+bytes(rgb).hex() for rgb in cones.pens],
             'Four cones can stand together. A hit leaves the car with a quarter of its speed and breaks the cone. The grey fifth marker shows a coordinate the game reads past when it moves to the next course.'),
        item('Poppers', 9, 0x51A8, 0x51C0, 3, 32, pictures(0x55E0,8), post_pens,
             'These three posts rise and retract. Each changes one collision cell at the end of the movement. The timers wait for more than 32, 64 or 96 ticks. See Chapter 40 for the moving collision map.'),
        item('Red bonus', 12, 0x5EBC, 0x5EFC, 8, 32,
             [board.road_bonus.art[k] for k in (0x54A6,0x54B6)],
             {1:'#908080',6:'#f0f0f0',7:'#d00000',9:'#c0c0b0',12:'#504060'},
             'One draw chooses the award and a second chooses one of eight positions. The two pictures share the same sites. A sign reading 150 pays 100 points and a sign reading 100 pays 150.'),
        item('Oil',9,0x4B48,0x4B88,8,32,h.art[0],PENS[0],
             'The game picks one of eight locations. A separate draw selects the picture of the spill. Hitting it spins the car.'),
        item('Water',9,0x4C08,0x4C28,4,32,h.art[2],PENS[2],
             'The game chooses from four puddle sites if the stage and clock allow water. Entering a puddle halves the speed. A car must leave before the same puddle can slow it again.')
    ]
