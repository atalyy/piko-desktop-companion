import io
import sys
import wave
from array import array
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from math import sin, tau


@lru_cache(maxsize=8)
def chirp(volume: int, pitch: int) -> bytes:
    rate = 16000
    duration = .13
    progress = (sample / rate / duration for sample in range(int(rate * duration)))
    samples = array("h", (
        int(5000 * volume / 100 * sin(tau * (pitch + 160 * fraction) * fraction * duration)
            * min(1, fraction * 16) * (1 - fraction) ** 2)
        for fraction in progress
    ))
    stream = io.BytesIO()
    with wave.open(stream, "wb") as output:
        output.setparams((1, 2, rate, 0, "NONE", ""))
        output.writeframes(samples.tobytes())
    return stream.getvalue()


class Audio:
    def __init__(self):
        self.worker = ThreadPoolExecutor(max_workers=1)
        self.playing = None

    def play(self, volume: int, *, pitch: int) -> None:
        if sys.platform != "win32" or not volume or (self.playing and not self.playing.done()):
            return
        import winsound
        self.playing = self.worker.submit(winsound.PlaySound, chirp(volume, pitch),
                                          winsound.SND_MEMORY | winsound.SND_NODEFAULT)

    def close(self) -> None:
        self.worker.shutdown(wait=False, cancel_futures=True)
