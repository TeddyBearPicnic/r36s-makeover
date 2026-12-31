#!/usr/bin/env python3
"""Full-screen result page for the R36S tools (replaces a plain text dump + fixed wait).
  screen.py FILE SECONDS
- First line of the file is the title, a following ==== / ---- line is dropped.
- Up/Down (or Left/Right for pages) scroll long reports; A, B or START closes it right away.
- Closes by itself after SECONDS of no buttons (the countdown restarts whenever you press something).
Exit 0 when shown; anything else means the caller should fall back to the old plain page."""
import os, sys, time, glob, select, struct, textwrap

ESC = "\033["
EV_KEY, EV_ABS = 1, 3
FMT = "llHHi"; SZ = struct.calcsize(FMT)


def at(r, c): return "%s%d;%dH" % (ESC, r, c)


def keymap():
    km = {0x13b: "CLOSE", 0x13a: "CLOSE", 0x220: "UP", 0x221: "DOWN", 0x222: "PGUP", 0x223: "PGDN",
          0x130: "CLOSE", 0x131: "CLOSE"}
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import padmap
        m = padmap.mapping()
        for k in ("a", "b", "start", "select"):
            if k in m: km[m[k]] = "CLOSE"
        for k, v in (("up", "UP"), ("down", "DOWN"), ("left", "PGUP"), ("right", "PGDN")):
            if k in m: km[m[k]] = v
    except Exception:
        pass
    return km


def devices():
    out = []
    for p in sorted(glob.glob("/dev/input/event*")):
        try: out.append(os.open(p, os.O_RDONLY | os.O_NONBLOCK))
        except OSError: pass
    return out


def read_button(devs, km, timeout):
    r, _, _ = select.select(devs, [], [], timeout) if devs else ([], [], time.sleep(timeout))
    for fd in r or []:
        try: data = os.read(fd, SZ * 64)
        except OSError: continue
        for i in range(0, len(data) - SZ + 1, SZ):
            _, _, typ, code, val = struct.unpack(FMT, data[i:i + SZ])
            if typ == EV_KEY and val == 1 and code in km: return km[code]
            if typ == EV_ABS and code in (16, 17) and val:
                return {(17, -1): "UP", (17, 1): "DOWN", (16, -1): "PGUP", (16, 1): "PGDN"}[(code, 1 if val > 0 else -1)]
    return None


def layout(path, width):
    raw = open(path, encoding="utf-8", errors="replace").read().replace("\t", "    ").splitlines()
    while raw and not raw[0].strip(): raw.pop(0)
    title = raw.pop(0).strip() if raw else "R36S"
    if raw and set(raw[0].strip()) <= set("=-") and raw[0].strip(): raw.pop(0)
    while raw and not raw[0].strip(): raw.pop(0)
    lines = []
    for ln in raw:
        ind = len(ln) - len(ln.lstrip(" "))
        body = ln.strip()
        if not body: lines.append(""); continue
        if set(body) <= set("=-_"): lines.append("\x01"); continue          # a divider
        for j, part in enumerate(textwrap.wrap(body, max(20, width - ind - 2)) or [""]):
            lines.append(" " * (ind + (2 if j else 0)) + part)
    while lines and not lines[-1].strip(): lines.pop()
    return title, lines


def style(ln, W):
    """Light emphasis without changing the words: headings, numbers-first rows, notes."""
    s = ln.strip()
    if ln == "\x01": return ESC + "2m" + "-" * (W - 4) + ESC + "0m"
    if s.isupper() and len(s) > 3: return ESC + "1;36m" + ln + ESC + "0m"                 # section heading
    if s.endswith(":") and len(s) < 40: return ESC + "1;37m" + ln + ESC + "0m"
    if s.startswith(("OK", "ok ", "Done", "done")) or " is ON" in s: return ESC + "32m" + ln + ESC + "0m"
    if s.startswith(("missing", "MISSING", "Could not", "could not", "No ", "Safety", "Something")): return ESC + "33m" + ln + ESC + "0m"
    if s.startswith(("(", "Run again", "Full list", "Tip")): return ESC + "2m" + ln + ESC + "0m"
    return ln


def main():
    path, secs = sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else 8
    try:
        sz = os.get_terminal_size(sys.stdout.fileno()); W, H = max(40, min(sz.columns, 120)), max(16, min(sz.lines, 50))
    except OSError:
        W, H = 80, 30
    title, lines = layout(path, W - 4)
    body = H - 4
    devs = devices(); km = keymap()
    top = 0; last = time.time(); limit = max(secs, 6 if len(lines) <= body else 20)
    w = sys.stdout.write
    try:
        while True:
            left = limit - (time.time() - last)
            if left <= 0: break
            w(ESC + "?25l" + ESC + "0m" + ESC + "2J")
            w(at(1, 1) + ESC + "30;46m" + " " * W + at(1, 3) + ESC + "1;30;46m" + title[:W - 6] + ESC + "0m")
            for i, ln in enumerate(lines[top:top + body]):
                w(at(3 + i, 3) + style(ln, W))
            more = len(lines) > body
            if more:
                bar_h = max(1, body * body // len(lines)); bar_y = 3 + (body - bar_h) * top // max(1, len(lines) - body)
                for r in range(body): w(at(3 + r, W) + (ESC + "36m|" if bar_y <= 3 + r < bar_y + bar_h else ESC + "2m.") + ESC + "0m")
            a, b_, dim, off = ESC + "1;31mA" + ESC + "0m", ESC + "1;33mB" + ESC + "0m", ESC + "2m", ESC + "0m"
            if more: foot = "  %s/%s close   Up/Down scroll   Left/Right page   %s%ds%s" % (a, b_, dim, int(left + .99), off)
            else: foot = "  %s or %s close     %scloses in %ds  -  also saved in Tools as a .txt%s" % (a, b_, dim, int(left + .99), off)
            w(at(H, 1) + foot)
            sys.stdout.flush()
            b = read_button(devs, km, 1.0)
            if not b: continue
            last = time.time()
            if b == "CLOSE": break
            if b == "UP": top = max(0, top - 1)
            elif b == "DOWN": top = min(max(0, len(lines) - body), top + 1)
            elif b == "PGUP": top = max(0, top - body + 2)
            elif b == "PGDN": top = min(max(0, len(lines) - body), top + body - 2)
    finally:
        w(ESC + "0m" + ESC + "2J" + ESC + "H" + ESC + "?25h"); sys.stdout.flush()
        for fd in devs:
            try: os.close(fd)
            except OSError: pass
    return 0


if __name__ == "__main__":
    try: sys.exit(main())
    except Exception:
        sys.exit(3)
