"""Reads (never writes) the achievement list Steam keeps on this PC."""
import glob, os, re, struct


def _vdf(b):
    p = [0]

    def s():
        e = b.index(b"\0", p[0]); v = b[p[0]:e].decode("utf-8", "replace"); p[0] = e + 1; return v

    def node():
        d = {}
        while p[0] < len(b):
            t = b[p[0]]; p[0] += 1
            if t == 8: break
            k = s()
            if t == 0: d[k] = node()
            elif t == 1: d[k] = s()
            elif t in (2, 4, 6): d[k] = struct.unpack_from("<I", b, p[0])[0]; p[0] += 4
            elif t == 3: d[k] = struct.unpack_from("<f", b, p[0])[0]; p[0] += 4
            elif t in (7, 10): d[k] = struct.unpack_from("<Q", b, p[0])[0]; p[0] += 8
            else: raise ValueError("unknown type %d" % t)
        return d
    return node()


def _name(x, fallback):
    if isinstance(x, dict): return x.get("english") or next((v for k, v in x.items() if k != "token"), fallback)
    return x or fallback


def achievements(stats_dir, appid):
    """-> None if Steam has no list for this game, else [(id, name, how to get it, earned)]"""
    sch = os.path.join(stats_dir, "UserGameStatsSchema_%s.bin" % appid)
    if not os.path.isfile(sch): return None
    root = _vdf(open(sch, "rb").read())
    root = root.get(str(appid), root)
    got = {}
    # the newest file wins if more than one Steam account has used this PC
    mine = [f for f in glob.glob(os.path.join(stats_dir, "UserGameStats_*_%s.bin" % appid)) if re.search(r"Stats_\d+_\d+\.bin$", f)]
    if mine:
        c = _vdf(open(max(mine, key=os.path.getmtime), "rb").read())
        got = c.get("cache", c)
    out = []
    for sid, st in (root.get("stats") or {}).items():
        bits = st.get("bits") if isinstance(st, dict) else None
        if not isinstance(bits, dict): continue
        g = got.get(sid) if isinstance(got.get(sid), dict) else {}
        data = g.get("data", 0); times = g.get("AchievementTimes") or {}
        for n, a in bits.items():
            d = a.get("display") or {}
            hidden = str(d.get("hidden", "0")) == "1"
            on = bool(isinstance(data, int) and data >> int(n) & 1) or n in times
            nm = _name(d.get("name"), a.get("name", "?"))
            out.append((a.get("name", nm), nm, "Hidden" if hidden and not on else _name(d.get("desc"), ""), on))
    return out
