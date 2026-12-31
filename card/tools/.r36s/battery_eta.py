#!/usr/bin/env python3
"""Estimates time left from the battery history the scheduler records every 5 minutes."""
import sys
rows = []
for line in open(sys.argv[1]):
    try:
        t, c, s = line.strip().split(",", 2); rows.append((int(t), int(c), s))
    except ValueError:
        pass
if not rows: sys.exit()
now_t, now_c, now_s = rows[-1]
if now_s.lower().startswith("charg"):
    print(f"  Charging - {now_c}%"); sys.exit()
# last continuous discharging stretch
seg = [rows[-1]]
for r in reversed(rows[:-1]):
    if r[2].lower().startswith("charg") or seg[-1][0] - r[0] > 1800: break
    seg.append(r)
seg.reverse()
dt = (seg[-1][0] - seg[0][0]) / 3600; dc = seg[0][1] - seg[-1][1]
if dt >= 0.5 and dc >= 2:
    rate = dc / dt; left = now_c / rate
    print(f"  Time left ~{int(left)}h {int(left % 1 * 60):02d}m  (using about {rate:.0f}% an hour lately)")
else:
    print("  Time left: still learning - check again after 30+ minutes of play")
