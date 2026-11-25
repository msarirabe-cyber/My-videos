"""Mocap timeline helper: place clips at exact video times (seconds), filling
gaps with calm standing idle, so every action starts on its word."""
import math
import mocap

FPS = 30


class Track:
    def __init__(self, idle='idle_standing', idle_range=(0.5, 15.5)):
        self.seq = mocap.Sequence(FPS)
        self.t = 0.0                # output time where the chain currently ends
        self.idle = idle; self.idle_range = idle_range
        self.idle_pos = idle_range[0]
        self.items = []

    def _dur(self, start, end, speed, hold):
        return (end - start) / speed + hold

    def at(self, time, clip, start, end, speed=1.0, blend=0.4, hold=0.0, turn=0.0):
        """put clip[start:end] so that its first frame plays at `time`."""
        bl = blend if self.items else 0.0
        gap = time + bl - self.t
        if gap > 0.15:
            # idle fill so the clip starts on time (fill blends with its own 0.4 s)
            self._fill_exact(gap)
            bl = blend
        self.seq.add(clip, start=start, end=end, blend=bl, speed=speed, hold=hold, turn=turn)
        self.items.append((clip, self.t - bl))
        self.t = self.t - bl + self._dur(start, end, speed, hold)
        return self

    def _fill_exact(self, total):
        """append idle covering `total` output seconds (incl. its own blend)."""
        a, b = self.idle_range
        first = not self.items
        remaining = total
        while remaining > 0.05:
            bl = 0.0 if first else 0.4
            want = max(remaining + bl, bl + 0.25)
            if b - self.idle_pos < min(want, 0.8):
                self.idle_pos = a                     # wrap the idle clip
            seg = min(want, b - self.idle_pos)
            self.seq.add(self.idle, start=self.idle_pos, end=self.idle_pos + seg, blend=bl)
            self.items.append(('idle', self.t - bl))
            self.t = self.t - bl + seg
            self.idle_pos += seg
            remaining -= seg - bl
            first = False

    def until(self, time):
        """idle until `time`."""
        if time > self.t + 0.1:
            self._fill_exact(time - self.t)
        return self
