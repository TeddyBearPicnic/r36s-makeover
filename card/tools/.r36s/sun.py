#!/usr/bin/env python3
"""Today's sunrise and sunset, as minutes after midnight: "471 1005". Works without internet.
Where you are comes from tools/my-place.txt ("51.51, -0.13") if it is there, else from the time zone's own city."""
import os, re, sys, math, datetime as dt
TOOLS = [r + "/tools/my-place.txt" for r in os.environ.get("R36S_ROOTS", "/roms /roms2").split()]
ALIAS = {"EST": "America/New_York", "EST5EDT": "America/New_York", "CST6CDT": "America/Chicago", "MST": "America/Denver", "MST7MDT": "America/Denver", "PST8PDT": "America/Los_Angeles", "US/Eastern": "America/New_York", "US/Central": "America/Chicago", "US/Mountain": "America/Denver",
         "US/Pacific": "America/Los_Angeles", "US/Arizona": "America/Phoenix", "US/Alaska": "America/Anchorage", "US/Hawaii": "Pacific/Honolulu", "HST": "Pacific/Honolulu", "Canada/Eastern": "America/Toronto", "Canada/Central": "America/Winnipeg", "Canada/Mountain": "America/Edmonton", "Canada/Pacific": "America/Vancouver",
         "Canada/Atlantic": "America/Halifax", "GB": "Europe/London", "Eire": "Europe/Dublin", "Japan": "Asia/Tokyo", "Singapore": "Asia/Singapore", "Hongkong": "Asia/Hong_Kong", "PRC": "Asia/Shanghai", "ROK": "Asia/Seoul", "NZ": "Pacific/Auckland", "CET": "Europe/Berlin", "MET": "Europe/Berlin", "EET": "Europe/Helsinki", "WET": "Europe/Lisbon", "Asia/Calcutta": "Asia/Kolkata", "Australia/NSW": "Australia/Sydney", "Australia/Victoria": "Australia/Melbourne"}


def zone():
    if os.environ.get("TZ"): return os.environ["TZ"].lstrip(":")
    for f in ("/etc/localtime",):
        m = re.search(r"zoneinfo/(?:posix/|right/)?(.+)$", os.path.realpath(f))
        if m: return m.group(1)
    try: return open("/etc/timezone").read().strip()
    except OSError: return ""


def place(z=None):
    for f in TOOLS:
        try: m = re.search(r"(-?\d+(?:\.\d+)?)\s*[,; ]\s*(-?\d+(?:\.\d+)?)", open(f, encoding="utf-8", errors="replace").read())
        except OSError: continue
        if m and abs(float(m.group(1))) <= 90 and abs(float(m.group(2))) <= 180: return float(m.group(1)), float(m.group(2))
    z = z or zone(); z = ALIAS.get(z, z)
    for f in ("zone.tab", "zone1970.tab"):
        try: L = open(os.environ.get("R36S_ZONES", "/usr/share/zoneinfo/") + f, encoding="utf-8").read().splitlines()
        except OSError: continue
        for l in L:
            p = l.split("\t")
            if len(p) > 2 and p[2] == z:
                m = re.match(r"([+-])(\d\d)(\d\d)(\d\d)?([+-])(\d{3})(\d\d)(\d\d)?$", p[1])
                if m:
                    g = m.groups(); v = lambda s, d, mi, se: (-1 if s == "-" else 1) * (int(d) + int(mi) / 60.0 + int(se or 0) / 3600.0)
                    return v(*g[:4]), v(*g[4:])
    return None


def sun(lat, lon, day, off):
    """NOAA's short formula, good to a minute or two. off = hours ahead of UTC. None near the poles in winter and summer."""
    g = 2 * math.pi / 365 * (day.timetuple().tm_yday - 1); r = math.radians
    eq = 229.18 * (0.000075 + 0.001868 * math.cos(g) - 0.032077 * math.sin(g) - 0.014615 * math.cos(2 * g) - 0.040849 * math.sin(2 * g))
    de = 0.006918 - 0.399912 * math.cos(g) + 0.070257 * math.sin(g) - 0.006758 * math.cos(2 * g) + 0.000907 * math.sin(2 * g) - 0.002697 * math.cos(3 * g) + 0.00148 * math.sin(3 * g)
    c = math.cos(r(90.833)) / (math.cos(r(lat)) * math.cos(de)) - math.tan(r(lat)) * math.tan(de)
    if abs(c) > 1: return None
    ha = math.degrees(math.acos(c)); noon = 720 - 4 * lon - eq + off * 60
    return int(round(noon - 4 * ha)), int(round(noon + 4 * ha))


def today(now=None):
    now = now or dt.datetime.now().astimezone(); p = place()
    s = sun(p[0], p[1], now.date(), now.utcoffset().total_seconds() / 3600.0) if p else None
    return s if s and 120 <= s[0] < s[1] <= 1438 else (480, 1200)          # can't tell: 8 to 8


if __name__ == "__main__": print("%d %d" % today())
