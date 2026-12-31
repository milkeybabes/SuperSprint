"""Native T-11 drone steering study. Coordinates in 1/64 pixel units, Y up."""

from dataclasses import dataclass, field
from collections import deque
from recovery import Rescue, RescueTables, begin as rescue_car
from gates import Tables as GateTables
from hazards import Tables as HazardTables
from handling import Human, Performance
from jump import Flight, RampTables, return_to_track
from collision import edge_zone, fall_step
from collision import Tables, Contact, start_wall, wall_motion, probe_wall
from local_data import load_data
import struct
from atlas import (
    decode,
    bridge_study,
    race_tables,
    normal_checkpoint,
    target_speed,
    speed_update,
    bridge_transition,
    terrain_selector,
)


class Board:
    def __init__(self, path=None):
        self.chip, self.score_seed = load_data(path)
        rom = bytearray(32768)
        rom[::2], rom[1::2] = self.chip[330], self.chip[331]
        pair = bytearray(65536)
        pair[::2], pair[1::2] = self.chip[329], self.chip[325]
        self.sound_map = rom
        self.tracks = bridge_study(rom, [decode(self.chip, i) for i in range(8)])
        self.tables = race_tables(self.chip, rom, self.tracks)
        self.sine = rom[0x7848:0x7851]
        self.velocity = struct.unpack_from("<128H", pair, 0x4C68)
        self.probes = [
            struct.unpack_from("<6h", pair, 0x52A8 + h * 16) for h in range(32)
        ]
        self.rescue = RescueTables(rom, pair, self.chip)
        from road_bonus import BonusTables
        self.road_bonus = BonusTables(pair, self.chip)
        self.gate_tables = GateTables(rom, pair, self.chip)
        self.hazards = HazardTables(rom, pair, self.chip)
        self.performance = Performance(rom, pair)
        self.ramps = RampTables(rom)
        self.contact = Tables(rom, pair)
        self.start = struct.unpack_from("<16H", pair, 0xFE9C)

    def power(self, speed, player=None, setting=0):
        if player:
            return self.performance.velocity[player.tune[0]][speed >> 8]
        return self.velocity[32 * setting + (speed >> 8)]

    def vector(self, h, speed, setting=0, player=None, projected=False):
        # $ACF4..$AE04. The T-11 uses a quarter wave and truncates before negation.
        magnitude = self.power(speed, player, setting) >> 4
        k = h & 7
        dx = magnitude * self.sine[8 - k] >> 6
        dy = magnitude * self.sine[k] >> 6
        if h & 8:
            dx, dy = dy, dx
        if 8 <= h < 24:
            dx = -dx
        if h >= 16:
            dy = -dy
        # AD88 and ADCA double the signed components for the probe
        # origin before the displacement loses its low three bits.
        if projected:
            return 2 * dx, 2 * dy
        return dx & ~7, dy & ~7


@dataclass
class Drone:
    car: int
    x: int
    y: int
    heading: int
    speed: int = 0
    expected: int = 2
    progress: int = 2
    laps: int = 0
    zone: int = 0
    route: int = 0
    ramp: bool = False
    target: int = 0
    style: int = 0
    drawn_style: int = 0
    drawn_heading: int = 0
    held: int | None = None
    guide: int = 0
    cell: int = 0
    player: Human | None = None
    pace: int = 0
    spin_path: int | None = None
    hit: Contact = field(default_factory=Contact)
    flight: Flight = field(default_factory=Flight)
    trail: deque = field(default_factory=lambda: deque(maxlen=90))

    rescue: Rescue | None = None
    # The cabinet uses the two road reads at 8BDE and 8BE2. Independent
    # teaching examples can also run with an immediate cell lookup.
    cabinet_timing: bool = False
    # 8BEC suppresses the applied step while 51CA still sees the plan.
    blocked_step: tuple = (0, 0)
    pending_cell: int = 0
    race_cell: int | None = None
    angle_fraction: int = 0
    # Motion-object coordinates before the pending velocity is integrated.
    origin: tuple | None = None

    @property
    def carried(self):
        return self.rescue is not None and self.rescue.carried

    @classmethod
    def grid(cls, b, slot, n):
        x, y = b.start[slot], b.start[slot + 8] - n * 0x380
        if slot == 7 and n == 3:
            x, y = x - 0x900, b.start[slot + 8] - 0x380
        heading = 16 if 2 <= slot <= 6 else 0
        return cls(n, x, y + 0x2000, heading, drawn_heading=heading)

    @property
    def position(self):
        return (self.x + 1024) // 64, 512 - (self.y + 1024) // 64

    @property
    def display_position(self):
        """The object latch shows this origin while the next move is queued."""
        if not self.cabinet_timing or self.origin is None or self.rescue:
            return self.position
        x, y = self.origin
        return (x + 1024) // 64, 512 - (y + 1024) // 64

    def step(self, b, slot, tick, level=3, probe=2, contacts=False, others=(), updates=None):
        self.origin = self.x, self.y
        if self.rescue:
            suspended = self.carried
            self.rescue.advance(b, self, tick)
            if suspended:
                self.flight.event = ""
                return
        h = self.hit
        self.blocked_step = (0, 0)
        if contacts and not h.safe:
            h.recent = h.safe = self.snapshot()
        track = b.tracks[slot]
        human = self.player
        owner = next((c.player for c in others if c.player), None) if others else human
        if contacts and owner:
            updates = owner.track
        motion = (
            human.angle >> 8
            if human
            else (self.heading if self.spin_path is None else self.spin_path)
        )
        dx, dy = b.vector(motion, self.speed, player=human)
        ox, oy = (
            b.probes[self.heading][probe * 2 : probe * 2 + 2]
            if probe < 3
            else (1024, 1024)
        )
        col = max(0, min(63, (self.x + dx + ox) >> 9))
        row = max(0, min(47, 63 - ((self.y + dy + oy) >> 9)))
        i = row * 64 + col
        demo = bool(updates and updates.demo_age)
        buffered = self.cabinet_timing and not human
        if buffered:
            # D790 skips the control pass until the first probe arrives.
            if not self.cell:
                if self.pending_cell:
                    # D790 sees a valid previous sample at the next grid.
                    # The first steering lookup trails the speed check.
                    if demo and updates.demo_age == 1:
                        if tick % 4 == self.car:
                            self.target = target_speed(b.tables, track, 0, level, self.pace, self.car)
                            self.speed = speed_update(b.tables, self.speed, self.target, self.car, 1)
                        self.cell = self.pending_cell
                        self.origin = self.x, self.y
                        px, py = b.vector(self.heading, self.speed, projected=True)
                        self.read_next(b, tick, self.x + px, self.y + py)
                        dx, dy = b.vector(self.heading, self.speed)
                        self.x += dx
                        self.y += dy
                        return
                    else:
                        self.heading = (track["field"][3072] & 31) if demo else 0
                self.cell = self.pending_cell
                self.read_next(b, tick, self.x, self.y)
                return
        elif human or tick == 0 or tick % 2 == self.car % 2:
            self.cell = i
            if contacts:
                probe_wall(b, slot, self, self.x + dx, self.y + dy, updates)
        i = self.cell
        row, col = divmod(i, 64)
        self.guide = track["field"][3072 + i]
        raw = track["field"][i]
        if updates and updates.gates:
            raw = updates.gates.words.get(i, raw)
        if updates and i in updates.words:
            raw = 0
        self.style = terrain_selector(raw)
        race = track["race"][(row >> 1) * 32 + (col >> 1)]
        if human and self.cabinet_timing:
            # D4D2 stores the 32 by 24 index. D244 reads it on the next pass.
            race = track["race"][self.race_cell] if self.race_cell is not None else 0
        prior_hold = self.held
        if race >> 4 == self.expected:
            self.expected, self.progress, self.laps = normal_checkpoint(
                race, self.expected, self.progress, self.laps
            )
            if updates and updates.gates and slot >= 3:
                updates.gates.checkpoint(self, tick)
            elif slot >= 3 and not human:
                self.gate(slot)

        zone = self.guide >> 5
        was_ramp = self.ramp
        previous = self.zone
        if track["handlers"][1]:
            corner = (
                contacts
                and slot == 7
                and self.route == 1
                and self.zone == 2
                and zone == 3
                and edge_zone(b, self)
            )
            falling = self.route == 3
            self.route = bridge_transition(self.zone, zone, self.route, slot, corner)
            if falling:
                if updates and h.fall_time >= 31:
                    h.fall_time = 0
                    rescue_car(b, slot, self, others, tick, "Bridge fall")
                    return
                fall_step(b, self)
                zone = self.zone
        self.zone = zone
        if human:
            human.update(self, b.performance, tick, zone)
        else:
            if contacts:
                start_wall(b, self)
            # D784..D78A lock guidance during a slide (0080) or an active bump.
            locked = contacts and (
                h.response or h.partner or (self.cabinet_timing and h.slide is not None)
            )
            if not locked and (not was_ramp or zone in (1, 7)):
                self.angle_fraction = 0
                if self.spin_path is not None:
                    self.heading = (self.heading + 1) & 31
                    if self.heading == self.spin_path:
                        self.spin_path = None
                if self.spin_path is None:
                    hold = prior_hold if buffered else self.held
                    self.heading = self.guide & 31 if hold is None else hold
            self.target = target_speed(
                b.tables, track, race, level, self.pace, self.car
            )
            if not locked and tick % 4 == self.car:
                self.speed = speed_update(
                    b.tables, self.speed, self.target, self.car, min(250, updates.demo_age if demo else tick)
                )
        if track["handlers"][0]:
            if self.flight.cap is not None and zone in (2, 3, 4, 5, 6) and self.ramp:
                self.speed = min(self.speed, self.flight.cap << 8)
            if self.flight.update(b, self, slot, zone, previous, others or [self]):
                if updates:
                    rescue_car(b, slot, self, others, tick, "Missed jump")
                    return
                return_to_track(b, self, slot)
                if human:
                    human.angle = self.heading << 8
                    human.spin = False
                return
        motion = (
            human.angle >> 8
            if human
            else (self.heading if self.spin_path is None else self.spin_path)
        )
        if contacts and human:
            start_wall(b, self)
            if human.spin:
                self.speed = max(0x800, self.speed)
        if self.spin_path is not None:
            self.speed = max(0x800, self.speed)
        if contacts:
            if h.response:
                if h.response == 7 and updates:
                    rescue_car(b, slot, self, others, tick, "Wall")
                    return
                nose, age = self.heading, h.age
                motion = wall_motion(b, self)
                if human and self.cabinet_timing:
                    # 4106, 419A..41C4. Turn the travel word only on entry.
                    # B180 snaps back to the nose after the response expires.
                    if not h.response or (h.mask == 4 and h.age == age):
                        human.angle = self.heading << 8
                    elif age == 0:
                        human.angle = (human.angle + ((motion - nose) << 8)) & 8191
                    motion = human.angle >> 8
                elif human:
                    human.angle = motion << 8
            elif h.slide is not None:
                motion = h.slide
            if not h.mask and not h.response and self.held is None:
                # $7242–$7274. Rotate the two clear-road samples.
                h.distance += b.power(self.speed, human)
                if h.distance >= 0xC00:
                    h.distance = 0
                    h.safe, h.recent = h.recent, self.snapshot()
            self.origin = self.x, self.y
            if h.freeze and not self.cabinet_timing:
                h.freeze = False
                return
        if human and human.spin:
            self.heading = (self.heading + 1) & 31
            if self.heading == human.angle >> 8:
                human.spin = False
        dx, dy = b.vector(motion, self.speed, player=human)
        if track["handlers"][0]:
            self.flight.movement(b, motion, self.speed, human, cabinet=self.cabinet_timing)
        if human and self.cabinet_timing:
            px, py = b.vector(motion, self.speed, player=human, projected=True)
            ox, oy = b.probes[self.heading][4:6]
            self.race_cell = max(
                0, min(23, 31 - ((self.y + py + oy) >> 10))
            ) * 32 + max(0, min(31, (self.x + px + ox) >> 10))
        if buffered:
            px, py = b.vector(motion, self.speed, projected=True)
            origin_x, origin_y = self.x + px, self.y + py
        if h.freeze and self.cabinet_timing:
            h.freeze = False
            # The pair pass sees the attempted step even if the wall stops it.
            self.blocked_step = dx, dy
        else:
            self.x += dx
            self.y += dy
        self.trail.append(self.position)
        if buffered:
            self.cell = self.pending_cell
            self.read_next(b, tick, origin_x, origin_y)
            if self.held is not None and self.held != prior_hold:
                self.heading = self.held
            if contacts and tick % 2 == self.car % 2:
                probe_wall(b, slot, self, origin_x, origin_y, updates)

    def finish_probe(self, b, slot, tick, updates):
        # 8BDE still runs D162 and D3BA while A978 holds the cars.
        # The final projected sample can still cross a checkpoint.
        if tick % 2 != self.car % 2:
            return
        row, col = divmod(self.pending_cell, 64)
        race = b.tracks[slot]["race"][(row >> 1) * 32 + (col >> 1)]
        if race >> 4 == self.expected:
            self.expected, self.progress, self.laps = normal_checkpoint(
                race, self.expected, self.progress, self.laps
            )
            if slot >= 3:
                updates.gates.checkpoint(self, tick)
        dx, dy = b.vector(self.heading, self.speed, projected=True)
        self.read_next(b, tick, self.x + dx, self.y + dy)

    def read_next(self, b, tick, x, y):
        # D3D4 samples alternate drones. D55E writes the index that
        # D1B6 will decode on the next pass, before D7F0 uses it.
        if tick % 2 != self.car % 2:
            return
        ox, oy = b.probes[self.heading][4:6]
        col = max(0, min(63, (x + ox) >> 9))
        row = max(0, min(47, 63 - ((y + oy) >> 9)))
        self.pending_cell = row * 64 + col

    def refresh_pose(self, tick):
        # $B006..$B050, the $0517 selector controls the drawing record.
        if tick % 4 == self.car or self.flight.event == "Missed jump":
            self.drawn_heading = self.heading
            self.drawn_style = self.style

    def snapshot(self):
        return self.x, self.y, self.heading, self.held, self.route, self.zone, self.ramp

    def gate(self, slot):
        # $5C98 dispatches on the NEXT gate. Assume shortcut barriers closed.
        g = self.expected
        if slot in SAVE_HEADING.get(g, ()):
            self.held = self.guide & 31
        if g in (4, 11, 14) or slot in RESUME_GUIDE.get(g, ()):
            self.held = None


# Closed-route branches condensed from the bank $0C dispatch table at $5E5C.
# Keys are the next expected gate. Values list the affected circuit slots.
SAVE_HEADING = {
    3: (3, 4),
    6: (3, 4),
    7: (3, 5),
    8: (4, 6),
    9: (3, 7),
    10: (3, 7),
    12: (7,),
    13: (3, 5, 7),
}
RESUME_GUIDE = {7: (4,), 8: (3, 5, 7), 9: (4, 5), 10: (6,), 13: (4, 6)}
