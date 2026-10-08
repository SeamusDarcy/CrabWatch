"""Writes the Alert sounds next to this file: a few soft sine tones each. Run it to regenerate them."""

import math
import struct
import wave
from pathlib import Path

RATE = 44100
VOLUME = 0.25

# One sound per Alert kind: (frequency in Hz, seconds) per tone.
SOUNDS = {
    "done.wav": [(659.3, 0.11), (987.8, 0.22)],  # E5 then B5: rising, "finished"
    "needs_input.wav": [(880.0, 0.09), (880.0, 0.09), (698.5, 0.2)],  # A5 A5 F5: a nudge
}


def tone(freq, seconds):
    n = int(RATE * seconds)
    for i in range(n):
        # Short fade in, long fade out, so it is soft and does not click.
        envelope = min(1.0, i / (RATE * 0.01)) * (1 - i / n) ** 2
        yield VOLUME * envelope * math.sin(2 * math.pi * freq * i / RATE)


def write(path, tones):
    samples = [s for freq, seconds in tones for s in tone(freq, seconds)]
    with wave.open(str(path), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(RATE)
        f.writeframes(b"".join(struct.pack("<h", int(s * 32767)) for s in samples))


if __name__ == "__main__":
    for name, tones in SOUNDS.items():
        write(Path(__file__).parent / name, tones)
