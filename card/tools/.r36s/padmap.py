#!/usr/bin/env python3
"""Works out which raw button code is A, B, X, Y... on THIS handheld, from the menu's own controller
config (es_input.cfg) plus the controller's button list, the same way the menu (SDL) numbers buttons.
Used by the Menu Music picker and the Button Tester so A is always A."""
import os, glob, re

ES_INPUT = ["/home/ark/.emulationstation/es_input.cfg", "/etc/emulationstation/es_input.cfg",
            os.path.expanduser("~/.emulationstation/es_input.cfg")]
BTN_MISC, BTN_JOYSTICK, KEY_MAX = 0x100, 0x120, 0x2ff


def _key_caps(event):
    try: words = open("/sys/class/input/%s/device/capabilities/key" % event).read().split()
    except OSError: return []
    bits = 64 if os.uname().machine in ("aarch64", "x86_64") else 32
    codes = []
    for wi, w in enumerate(reversed(words)):           # the last word holds the lowest codes
        v = int(w, 16)
        for b in range(bits):
            if v >> b & 1: codes.append(wi * bits + b)
    return sorted(codes)


def sdl_order(codes):
    """SDL's Linux joystick numbering: BTN_JOYSTICK..KEY_MAX first, then BTN_MISC..BTN_JOYSTICK."""
    return [c for c in codes if BTN_JOYSTICK <= c < KEY_MAX] + [c for c in codes if BTN_MISC <= c < BTN_JOYSTICK]


def gamepad_event():
    best = None
    for p in sorted(glob.glob("/sys/class/input/event*")):
        ev = os.path.basename(p)
        try: name = open(p + "/device/name").read().strip()
        except OSError: continue
        caps = _key_caps(ev)
        if 0x130 in caps or 0x131 in caps:                # has gamepad buttons
            if best is None or "gamepad" in name.lower(): best = (ev, name, caps)
    return best


def mapping():
    """{'a': code, 'b': code, ...} for the built-in gamepad, or {} if it can't be worked out."""
    g = gamepad_event()
    if not g: return {}
    ev, name, caps = g
    order = sdl_order(caps)
    for cfg in ES_INPUT:
        try: txt = open(cfg, encoding="utf-8", errors="replace").read()
        except OSError: continue
        for block in re.findall(r"<inputConfig\b[^>]*>.*?</inputConfig>", txt, re.S):
            if 'type="joystick"' not in block or ('deviceName="%s"' % name) not in block: continue
            out = {}
            for nm, typ, idx in re.findall(r'<input name="([^"]+)" type="([^"]+)" id="(-?\d+)"', block):
                if typ == "button" and 0 <= int(idx) < len(order): out[nm.lower()] = order[int(idx)]
            if "a" in out and "b" in out: return out
    return {}


if __name__ == "__main__":
    m = mapping(); g = gamepad_event()
    print("pad:", g[1] if g else None)
    for k, v in sorted(m.items(), key=lambda kv: kv[1]): print("  %-12s 0x%x" % (k, v))
