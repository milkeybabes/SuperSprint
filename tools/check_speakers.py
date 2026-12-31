"""Audition live driving effects through the same pygame output as the game."""
import sys
from pathlib import Path
import pygame as pg

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "game"))
from driver import Board
from local_data import DataError
from race_audio import Mixer
from sound_view import Output
from audio_device import sound_buffer


def main():
    board = Board()
    out = Output(board)
    if not out.channel:
        raise RuntimeError(f"Unexpected device format {pg.mixer.get_init()}")
    print("Start at a comfortable volume. Ctrl+C stops the check.", flush=True)
    for name, cmd, blocks in (
        ("Blue engine, accelerate then lift off", 0x42, 300),
        ("Red engine, accelerate then lift off", 0x48, 300),
        ("Tyre skid", 0x61, 95),
        ("Wall contact", 0x45, 110),
        ("Helicopter rotor", 0x54, 150),
        ("Water", 0x5E, 90),
    ):
        mix = Mixer(out.tables, desktop=True)
        mix.send(cmd)
        if cmd in (0x42, 0x48):
            mix.send(cmd + 1)
            samples = mix.render(175)
            mix.send(cmd + 2)
            samples.extend(mix.render(blocks - 175))
        else:
            samples = mix.render(blocks)
        print(name, flush=True)
        out.channel.play(sound_buffer(samples))
        while out.channel.get_busy():
            pg.time.wait(15)
        pg.time.wait(220)


if __name__ == "__main__":
    try:
        main()
    except (DataError, pg.error, RuntimeError) as exc:
        raise SystemExit(f"Sound check failed: {exc}")
    except KeyboardInterrupt:
        pass
    finally:
        pg.quit()
