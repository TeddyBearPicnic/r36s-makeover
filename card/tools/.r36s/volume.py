#!/usr/bin/env python3
"""Even volume steps for the R36S.

The volume buttons move the sound chip in equal numbers, but ears don't work that way: most of the range is
silent and the last part jumps. This waits (without using the battery) for the volume to change. When it was a
button press, it moves to the next of 16 steps that sound evenly spaced. A big change (a slider, quiet hours)
is left alone. If the chip doesn't say how loud its steps are, this does nothing."""
import ctypes, json, os, sys, time

STEPS, QUIETEST = 16, -42.0            # dB below the loudest for step 1
MAP = "/tmp/r36s-volmap"               # read by the menu, so its volume bar shows the same steps
NOTE = os.environ.get("R36S_VOLNOTE", "/roms/tools/volume-report.txt")


class Mixer(object):
    def __init__(self, lib="libasound.so.2"):
        a = self.a = ctypes.CDLL(lib); L, P = ctypes.c_long, ctypes.c_void_p
        for f in ("snd_mixer_first_elem", "snd_mixer_elem_next"): getattr(a, f).restype = P; getattr(a, f).argtypes = [P]
        a.snd_mixer_selem_get_name.restype = ctypes.c_char_p; a.snd_mixer_selem_get_name.argtypes = [P]
        self.h = P()
        if a.snd_mixer_open(ctypes.byref(self.h), 0) < 0: raise OSError("no mixer")
        if a.snd_mixer_attach(self.h, b"default") < 0 or a.snd_mixer_selem_register(self.h, None, None) < 0 or a.snd_mixer_load(self.h) < 0: raise OSError("no sound card")
        found, e = {}, a.snd_mixer_first_elem(self.h)
        while e:
            if a.snd_mixer_selem_has_playback_volume(P(e)): found.setdefault(a.snd_mixer_selem_get_name(P(e)).decode("utf-8", "replace"), P(e))
            e = a.snd_mixer_elem_next(P(e))
        self.names = list(found)
        for n in ("Playback", "Master", "Speaker", "PCM"):
            if n in found: self.name = n; break
        else:
            if not found: raise OSError("no volume control")
            self.name = self.names[0]
        self.e = found[self.name]; lo, hi = L(), L()
        a.snd_mixer_selem_get_playback_volume_range(self.e, ctypes.byref(lo), ctypes.byref(hi)); self.lo, self.hi = lo.value, hi.value

    def get(self):
        v = ctypes.c_long(); self.a.snd_mixer_handle_events(self.h)
        self.a.snd_mixer_selem_get_playback_volume(self.e, 0, ctypes.byref(v)); return v.value

    def set(self, v): self.a.snd_mixer_selem_set_playback_volume_all(self.e, ctypes.c_long(v))

    def db(self, v):
        d = ctypes.c_long(); r = self.a.snd_mixer_selem_ask_playback_vol_dB(self.e, ctypes.c_long(v), ctypes.byref(d))
        return d.value / 100.0 if r >= 0 else None

    def wait(self): return self.a.snd_mixer_wait(self.h, -1)


def table(m):
    """[off, step 1 ... loudest] as chip values, or None if the chip can't say how loud they are"""
    all_ = [(v, m.db(v)) for v in range(m.lo, m.hi + 1)]
    if any(d is None for _, d in all_): return None
    top = all_[-1][1]
    if top - min(d for _, d in all_) < 20 or m.hi - m.lo < STEPS: return None
    out = [m.lo]
    for i in range(1, STEPS + 1):
        want = top + QUIETEST * (1 - (i - 1) / float(STEPS - 1))
        v = min(all_, key=lambda x: (abs(x[1] - want), -x[0]))[0]
        out.append(max(v, out[-1] + 1))
    return out if out[-1] <= m.hi else None


def step(t, was, now):
    """the next step up or down from `was`"""
    if now > was: return next((v for v in t if v > was), t[-1])
    return next((v for v in reversed(t) if v < was), t[0])


def by_menu():
    """True when the menu's own slider made the change (it touches this file)"""
    try: return abs(time.time() - os.stat("/tmp/r36s-volset").st_mtime) < 1.0
    except OSError: return False


def run(m, stop=None):
    t = table(m)
    try:
        with open(NOTE, "w") as f: f.write("volume control: %s (of %s)\nrange: %d to %d\nloudness: %s to %s dB\nsteps: %s\n" % (m.name, ", ".join(m.names), m.lo, m.hi, m.db(m.lo), m.db(m.hi), t))
    except OSError: pass
    if not t: return 0
    with open(MAP + ".new", "w") as f: f.write(" ".join("%.2f" % (100.0 * (v - m.lo) / (m.hi - m.lo)) for v in t))
    os.chmod(MAP + ".new", 0o644); os.replace(MAP + ".new", MAP)
    was, last = m.get(), 0.0; small = max(2, int((m.hi - m.lo) * 0.065))
    while not (stop and stop()):
        if m.wait() < 0: time.sleep(1); continue
        now = m.get()
        if now == was: continue
        if abs(now - was) > small or by_menu(): was = now; continue   # a slider or quiet hours
        t0 = time.monotonic()
        if t0 - last < 0.11: m.set(was); m.get(); continue            # held down: not too fast
        was = step(t, was, now); last = t0; m.set(was); m.get()
    return 0


if __name__ == "__main__":
    for tries in range(10):
        try: sys.exit(run(Mixer()))
        except OSError as e: err = e; time.sleep(3)
    print(err); sys.exit(0)
