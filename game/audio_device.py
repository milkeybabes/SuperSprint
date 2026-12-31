"""Keep the board at 24 kHz and adapt only the final playback buffer."""
from io import BytesIO
import os
import wave
import pygame as pg
from sound import RATE


def start_audio():
    # pg.init() can silently skip the mixer. Keep explicit errors for diagnosis.
    if not pg.mixer.get_init():
        for hz in (48000, 44100, RATE):
            try:
                pg.mixer.init(hz, -16, 2, 512, allowedchanges=0)
                break
            except pg.error as exc:
                print(f"Audio device failed at {hz} Hz: {exc}", flush=True)
    current = pg.mixer.get_init()
    print(f"Audio driver selection {os.getenv('SDL_AUDIODRIVER', 'system default')}, "
          f"pygame mixer {current}", flush=True)
    return current


def sound_buffer(samples):
    if pg.mixer.get_init() == (RATE, -16, 2):
        return pg.mixer.Sound(buffer=samples.tobytes())
    # SDL converts a labelled PCM stream to the open device's actual rate and
    # channel layout. Never feed unlabelled 24 kHz samples to a 48 kHz mixer.
    buf = BytesIO()
    with wave.open(buf, "wb") as stream:
        stream.setnchannels(2)
        stream.setsampwidth(2)
        stream.setframerate(RATE)
        stream.writeframes(samples.tobytes())
    buf.seek(0)
    return pg.mixer.Sound(file=buf)


def needs_buffer(channel):
    # A queued Sound can survive an underrun with no playback to consume it.
    # Never let that stale reference block the board's next update.
    return not channel.get_busy() or channel.get_queue() is None


def submit(channel, samples):
    block = sound_buffer(samples)
    # Rendering may take longer than the previous block. Check again here.
    if channel.get_busy():
        channel.queue(block)
    else:
        channel.stop()
        channel.play(block)
