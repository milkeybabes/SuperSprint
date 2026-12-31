"""Exercise non-native output formats and silent mixer startup failures."""
import os
os.environ["SDL_AUDIODRIVER"] = os.environ["SDL_VIDEODRIVER"] = "dummy"
from unittest.mock import patch
from array import array
import pygame as pg
from audio_device import sound_buffer, start_audio

for hz, channels in [(24000, 2), (48000, 2), (44100, 2), (48000, 1), (48000, 6)]:
    pg.mixer.quit()
    pg.mixer.init(hz, -16, channels, 512, allowedchanges=0)
    signal = array("h", [3000, 1200] * 576)
    block = sound_buffer(signal)
    assert abs(block.get_length() - 0.024) < 1.1/hz
    assert max(array("h", block.get_raw())) > 1000
pg.mixer.quit()
real_init = pg.mixer.init
def retry(rate, *args, **kwargs):
    if rate == 48000:
        raise pg.error("unsupported sample rate")
    real_init(rate, *args, **kwargs)
with patch.object(pg.mixer, "init", retry):
    assert start_audio() == (44100, -16, 2)
pg.quit()
print("PCM conversion and device retry passed.")

# Reproduce an idle mixer retaining an orphaned queued buffer. Rendering must
# resume even though get_queue() still returns a Sound.
from audio_device import needs_buffer, submit
from unittest.mock import Mock

channel = Mock()
channel.get_busy.return_value = False
channel.get_queue.return_value = object()
assert needs_buffer(channel)
with patch("audio_device.sound_buffer", return_value="fresh"):
    submit(channel, signal)
channel.stop.assert_called_once()
channel.play.assert_called_once_with("fresh")
channel.queue.assert_not_called()
channel.get_busy.return_value = True
assert not needs_buffer(channel)
channel.get_queue.return_value = None
assert needs_buffer(channel)
with patch("audio_device.sound_buffer", return_value="second"):
    submit(channel, signal)
channel.queue.assert_called_once_with("second")
print("Recovered idle playback with a stale queue.")
