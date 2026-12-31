"""Real-time stereo output. A paused study keeps its driver and oscillator state."""

import pygame as pg
from sound import SoundTables
from audio_device import needs_buffer, start_audio, submit
from race_audio import Requests, Mixer


class Output:
    def __init__(self, b, mute=False, desktop=True):
        self.desktop = desktop
        self.enabled = not mute
        self.tables = SoundTables(b.chip)
        self.channel = None
        self.connect()
        self.source = None
        self.replay = None

    def connect(self):
        if start_audio():
            self.channel = pg.mixer.Channel(0)
            self.channel.set_volume(float(self.enabled))

    def stop(self):
        if self.channel:
            self.channel.stop()
        self.source = None

    def rescue(self, view):
        case = view.case
        tick = case["frames"][view.i]["t"]
        if self.replay is not case or tick < self.last_tick:
            self.replay = case
            self.last_tick = -1
            self.demo = Requests()
            if not case["car"]:
                self.demo.send(0x42, "Engine")
        if self.last_tick < case["start"] <= tick:
            if not case["car"]:
                self.demo.send(0x47, "Stop")
            self.demo.send(0x56, "Crash")
            self.demo.send(0x54, "Rotor")
        if self.last_tick < case["release"] <= tick:
            self.demo.send(0x57, "Release")
            if not case["car"]:
                self.demo.send(0x42, "Restart")
        if self.last_tick < case["end"] <= tick:
            self.demo.send(0x55, "Fade")
        if (
            not case["car"]
            and tick != self.last_tick
            and not case["start"] <= tick < case["release"]
        ):
            self.demo.send(0x43 if tick < case["start"] else 0x44, "Pedal")
        self.last_tick = tick
        return self.demo

    def update(self, view, player, replay):
        if not self.channel:
            return
        self.channel.set_volume(float(self.enabled))
        if view is player and not player.compare:
            source = player.shop_audio if player.shop else player.audio
        elif view is replay:
            source = self.rescue(view)
        else:
            self.stop()
            return
        if self.source is not source:
            self.stop()
            self.source = source
            if not hasattr(source, "mixer"):
                source.mixer = Mixer(self.tables, desktop=self.desktop)
        # The main loop pauses on focus loss. An independent display-active
        # check could hold the mixer paused even while the race is running.
        if view.paused and not (view is player and player.shop):
            self.channel.pause()
            return
        self.channel.unpause()
        while source.pending:
            source.mixer.send(source.pending.popleft())
        # 24 ms per buffer. Prime the playing and waiting buffers at startup.
        for _ in range(2):
            if not needs_buffer(self.channel):
                break
            submit(self.channel, source.mixer.render(3))


def panel(p, stream):
    from drive import label, INK, GOLD, AQUA, DIM, WHITE

    p.fill(INK)
    label(p, 12, 12, "T-11   /   SOUND BUS", 28, GOLD)
    label(p, 12, 48, "Tick         Hex      Request", 20, DIM)
    for i, (tick, cmd, name) in enumerate(reversed(stream.history)):
        y = 78 + i * 29
        label(p, 12, y, tick, 20, DIM)
        label(p, 86, y, f"{cmd:02X}", 22, GOLD)
        label(p, 137, y, name, 19, WHITE if i else AQUA)
    label(p, 12, 445, "YM2151    /    8 channels", 23, AQUA)
    label(p, 12, 473, "Effect IDs, highest priority last", 18, DIM)
    if hasattr(stream, "mixer"):
        for i, line in enumerate(stream.mixer.fm.owners()):
            y = 505 + i * 24
            label(p, 12, y, i, 19, DIM)
            label(
                p,
                48,
                y,
                "  >  ".join(f"{e:02X}" for e, _ in line) or "–",
                19,
                GOLD if line else DIM,
            )
        ids = sorted({v.cmd for v in stream.mixer.pair.seq.voices.values()})
        label(
            p,
            12,
            711,
            "POKEY    " + ("  ".join(f"{i:02X}" for i in ids) or "idle"),
            21,
            AQUA,
        )
    else:
        label(p, 12, 510, "Awaiting audio device", 19, DIM)
    label(p, 12, 743, "F11    Return to instruments", 18, WHITE)
