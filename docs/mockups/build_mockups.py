"""Builds the static redesign mockups in this folder.

Design-only. Personal bests and the Percy Mason 2026 swims are Mia's real
published times (checked 30 Nov 2026); standards come from
data/qualifying-times.json. Ranking places other than 50 Free SC Cheshire are
illustrative. Run: python3 docs/mockups/build_mockups.py
"""

import json
import math
from pathlib import Path

HERE = Path(__file__).parent
STANDARDS = json.loads((HERE.parent.parent / "data" / "qualifying-times.json").read_text())

EVENTS = [
    ("Freestyle", [("50-freestyle", "50 Free"), ("100-freestyle", "100 Free"), ("200-freestyle", "200 Free"),
                   ("400-freestyle", "400 Free"), ("800-freestyle", "800 Free"), ("1500-freestyle", "1500 Free")]),
    ("Backstroke", [("50-backstroke", "50 Back"), ("100-backstroke", "100 Back"), ("200-backstroke", "200 Back")]),
    ("Breaststroke", [("50-breaststroke", "50 Breast"), ("100-breaststroke", "100 Breast"), ("200-breaststroke", "200 Breast")]),
    ("Butterfly", [("50-butterfly", "50 Fly"), ("100-butterfly", "100 Fly"), ("200-butterfly", "200 Fly")]),
    ("IM", [("100-im", "100 IM"), ("200-im", "200 IM"), ("400-im", "400 IM")]),
]
LABEL = {eid: label for _, evs in EVENTS for eid, label in evs}

SC_PB = {"50-freestyle": "35.89", "100-freestyle": "1:14.27", "200-freestyle": "2:41.31", "400-freestyle": "5:41.27",
         "800-freestyle": "12:11.41", "50-breaststroke": "50.71", "50-butterfly": "37.40", "100-butterfly": "1:30.27",
         "50-backstroke": "40.23", "100-backstroke": "1:26.81", "200-backstroke": "3:03.38", "200-im": "3:02.89",
         "100-im": "1:26.11"}
LC_PB = {"50-freestyle": "37.57", "100-freestyle": "1:19.48", "200-freestyle": "2:49.10", "400-freestyle": "5:57.91",
         "50-breaststroke": "54.39", "50-butterfly": "41.82", "100-butterfly": "1:30.56", "200-butterfly": "3:29.12",
         "50-backstroke": "43.12", "100-backstroke": "1:32.80", "200-backstroke": "3:11.71", "200-im": "3:12.29"}

MEET = "Percy Mason Memorial 2026"
SWIMS = [("100-im", 1, "1:26.11"), ("100-butterfly", 1, "1:30.27"), ("50-butterfly", 1, "37.40"),
         ("200-freestyle", 1, "2:41.31"), ("100-backstroke", 1, "1:26.81"), ("200-im", 1, "3:02.89"),
         ("100-freestyle", 1, "1:14.27"), ("400-freestyle", 1, "5:41.27")]

TURN = {"50-freestyle": 42.245, "100-freestyle": 42.245, "200-freestyle": 43.786, "400-freestyle": 44.233,
        "800-freestyle": 45.525, "1500-freestyle": 46.221, "50-breaststroke": 63.616, "100-breaststroke": 63.616,
        "200-breaststroke": 66.598, "50-butterfly": 38.269, "100-butterfly": 38.269, "200-butterfly": 39.76,
        "50-backstroke": 40.5, "100-backstroke": 40.5, "200-backstroke": 41.98, "200-im": 49.7, "400-im": 55.366}

NEAR = 0.02


def cs(text):
    if not text:
        return None
    parts = text.split(":")
    secs = float(parts[-1]) + (int(parts[0]) * 60 if len(parts) == 2 else 0)
    return round(secs * 100)


def fmt(c):
    if c is None:
        return "—"
    m, rest = divmod(c, 6000)
    s = rest / 100
    return f"{m}:{s:05.2f}" if m else f"{s:.2f}"


def gap(c):
    m, rest = divmod(abs(c), 6000)
    return f"{m}:{rest / 100:05.2f}" if m else f"{rest / 100:.2f}"


def convert(c, frm, to, eid):
    if c is None or frm == to:
        return c
    f = TURN.get(eid)
    if f is None:
        return None
    s = c / 100
    turns = (int(eid.split("-")[0]) / 100) ** 2 * 2
    out = (s + math.sqrt(s * s + 4 * f * turns)) / 2 if frm == "SC" else s - (f / s) * turns
    return math.floor(out * 10 + 0.5 + 1e-8) * 10


def band(std, age):
    for b in std["bands"]:
        if b["minAge"] <= age <= b["maxAge"]:
            return b
    return None


def standard(level, eid, age):
    std = STANDARDS["county" if level == "county" else "regional"]
    b = band(std, age)
    return cs(b["events"].get(eid)) if b else None


def best_in(course, eid):
    cands = [convert(cs(SC_PB.get(eid)), "SC", course, eid), convert(cs(LC_PB.get(eid)), "LC", course, eid)]
    cands = [c for c in cands if c is not None]
    return min(cands) if cands else None


def status(best, target):
    if best is None or target is None:
        return ""
    if best <= target:
        return "ok"
    if best <= target * (1 + NEAR):
        return "near"
    return ""


def bar(active_season="2027", sub="SE 1820449 · Girls · age 11 in 2027"):
    return f"""
<header class="bar">
  <a class="who" href="swimmer.html"><b>Mia Clarke</b><small>{sub}</small></a>
  <a class="pill" href="season.html">{active_season} ▾</a>
  <button class="icon" aria-label="Refresh">↻</button>
  <a class="icon" href="settings.html" aria-label="Settings">⚙</a>
</header>"""


def tabs(active):
    items = [("swims", "Swims", "≋"), ("pbs", "PBs", "★"), ("qts", "QTs", "◎"), ("rankings", "Rankings", "▲")]
    links = "".join(
        f'<a href="{key}.html"{" aria-current=page" if key == active else ""}><span>{icon}</span>{label}</a>'
        for key, label, icon in items
    )
    return f'<nav class="tabs">{links}</nav>'


def page(title, body, active, extra=""):
    return f"""<!doctype html>
<html lang="en-GB"><head><meta charset="utf-8">
<meta name="viewport" content="width=390, initial-scale=1">
<title>{title} · mockup</title>
<link rel="stylesheet" href="mockups.css"></head>
<body><div class="phone">{bar()}{body}{tabs(active)}</div>{extra}</body></html>
"""


def pbs_page(open_groups):
    age = 11
    rows_html = []
    for group, events in EVENTS:
        rows = []
        ok_c = ok_n = has_c = has_n = 0
        for eid, label in events:
            pb = cs(SC_PB.get(eid))
            if pb is None and LC_PB.get(eid) is None:
                continue
            c_std = standard("county", eid, age)
            n_std = standard("regional", eid, age)
            c_lc = convert(c_std, "SC", "LC", eid)
            c_st = status(best_in("SC", eid), c_std)
            n_st = status(best_in("LC", eid), n_std)
            cl_st = status(best_in("LC", eid), c_lc)
            ok_c += c_st == "ok"
            ok_n += n_st == "ok"
            has_c += c_std is not None
            has_n += n_std is not None

            def cell(value, st):
                return f'<td class="{st or ("na" if value is None else "")}">{fmt(value)}</td>'

            rows.append(
                f'<tr><td class="ev">{label}</td><td class="pb">{fmt(pb)}</td>'
                f'{cell(c_std, c_st)}{cell(n_std, n_st)}<td class="na">—</td>{cell(c_lc, cl_st)}</tr>'
            )
        if not rows:
            continue
        chips = f'<span class="chip{" ok" if ok_c else ""}">CHE {ok_c}/{has_c}</span><span class="chip{" ok" if ok_n else ""}">NW {ok_n}/{has_n}</span>'
        table = (
            '<table class="grid"><thead><tr><th>Event</th><th>PB</th><th>CHE</th><th>NW</th><th>NAT</th><th>CHE L</th></tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table>'
        )
        is_open = " open" if group in open_groups else ""
        rows_html.append(f'<details class="acc"{is_open}><summary>{group}<span class="sum">{chips}</span></summary>{table}</details>')

    body = f"""
<div class="controls">
  <div class="seg"><span class="on">25m PB</span><span>50m PB</span></div>
  <span class="spacer"></span>
  <div class="legend" style="padding:0"><span><i style="background:var(--good-bg);border:1px solid var(--good)"></i>Got it</span><span><i style="background:var(--close-bg);border:1px solid #d0891f"></i>Within 2%</span></div>
</div>
<div class="card">{"".join(rows_html)}</div>
<p class="mock-note">Mockup · real PBs (Swim England, 30 Nov 2026) vs 2027 standards</p>
"""
    return page("PBs", body, "pbs")


def swims_page(open_events):
    items = []
    for eid, place, time in SWIMS:
        t = cs(time)
        c_std = standard("county", eid, 11)
        n_std = standard("regional", eid, 11)
        t_lc = convert(t, "SC", "LC", eid)

        def line(level, std, mine, course, sub=""):
            if std is None:
                return f'<div class="line"><span class="lvl">{level}</span><span class="std">no time</span><span class="gap no">—</span></div>'
            if mine is None:
                return f'<div class="line"><span class="lvl">{level}</span><span class="std">{fmt(std)} {course}</span><span class="gap no">no conversion</span></div>'
            d = mine - std
            if d <= 0:
                g = f'<span class="gap ok">✓ {gap(d)} under</span>'
            else:
                cls = "near" if mine <= std * (1 + NEAR) else "no"
                g = f'<span class="gap {cls}">needs {gap(d)}</span>'
            return f'<div class="line"><span class="lvl">{level}</span><span class="std">{fmt(std)} {course}{sub}</span>{g}</div>'

        more = line("Cheshire", c_std, t, "25m") + line(
            "North West", n_std, t_lc, "50m", f' <span class="sub">(yours ≈ {fmt(t_lc)})</span>' if t_lc else ""
        )
        cls = f"p{place}" if place <= 3 else ""
        suffix = {1: "st", 2: "nd", 3: "rd"}.get(place, "th")
        is_open = " open" if eid in open_events else ""
        items.append(
            f'<details class="swim"{is_open}><summary><span class="pos {cls}">{place}{suffix}</span>'
            f'<span class="race">{LABEL[eid]}</span><span class="t">{time}</span><span class="tag">PB</span></summary>'
            f'<div class="more">{more}</div></details>'
        )
    body = f"""
<div class="controls">
  <select class="mini"><option>{MEET}</option></select>
  <span class="spacer"></span>
  <div class="seg"><span class="on">25m</span></div>
</div>
<p class="meta">8 swims · results checked 18:20</p>
<div class="list">{"".join(items)}</div>
<p class="mock-note">Mockup · Mia's real Percy Mason 2026 results · gaps vs 2027 standards</p>
"""
    return page("Swims", body, "swims")


def qts_page(level):
    age = 11
    rows = []
    for _, events in EVENTS:
        for eid, label in events:
            c = standard("county", eid, age)
            n = standard("regional", eid, age)
            cl = convert(c, "SC", "LC", eid)
            if level == "all":
                if c is None and n is None:
                    continue
                rows.append(
                    f'<tr><td class="ev">{label}</td><td>{fmt(c)}</td><td class="{"na" if cl is None else ""}">{fmt(cl)}</td>'
                    f'<td class="{"na" if n is None else ""}">{fmt(n)}</td><td class="na">—</td></tr>'
                )
            elif c is not None:
                rows.append(f'<tr><td class="ev">{label}</td><td class="pb">{fmt(c)}</td></tr>')
    if level == "all":
        head = "<tr><th>Event</th><th>CHE 25</th><th>CHE 50</th><th>NW 50</th><th>NAT</th></tr>"
    else:
        head = "<tr><th>Event</th><th>Cheshire 25m</th></tr>"
    seg = "".join(
        f'<a href="{href}" class="{"on" if key == level else ""}">{name}</a>'
        for key, name, href in [("all", "All", "qts.html"), ("cheshire", "Cheshire", "qts-cheshire.html"),
                                ("nw", "NW", "#"), ("nat", "National", "#")]
    )
    body = f"""
<div class="controls">
  <select class="mini"><option>Age 11</option></select>
  <div class="seg"><span class="on">Girls</span><span>Boys</span></div>
  <span class="spacer"></span>
</div>
<div class="controls" style="padding-top:0"><div class="seg">{seg}</div></div>
<div class="card"><table class="grid"><thead>{head}</thead><tbody>{"".join(rows)}</tbody></table></div>
<p class="mock-note">Mockup · 2027 standards from data/qualifying-times.json</p>
"""
    return page("QTs", body, "qts")


RANKS = {
    "SC": {"50-freestyle": ("3rd", "21st", "245th"), "100-freestyle": ("2nd", "14th", "160th"),
           "200-freestyle": ("1st", "9th", "88th"), "400-freestyle": ("1st", "6th", "71st"),
           "800-freestyle": ("1st", "3rd", "22nd"), "50-backstroke": ("4th", "26th", "290th"),
           "100-backstroke": ("2nd", "12th", "131st"), "200-backstroke": ("2nd", "8th", "69th"),
           "50-breaststroke": ("9th", "48th", ">500"), "50-butterfly": ("2nd", "15th", "176th"),
           "100-butterfly": ("1st", "7th", "64th"), "100-im": ("2nd", "11th", "118th"),
           "200-im": ("1st", "8th", "83rd")},
}


def rankings_page(open_event):
    items = []
    for _, events in EVENTS:
        for eid, label in events:
            r = RANKS["SC"].get(eid)
            if not r:
                continue
            more = ""
            if eid == open_event:
                more = (
                    '<div class="rank-more">'
                    f'<div class="line"><span class="lvl">Cheshire</span><b>{r[0]}</b><span>{SC_PB[eid]} · 27 Sep 2026 · Splash \'n Dash <a href="#">list</a></span></div>'
                    f'<div class="line"><span class="lvl">North West</span><b>{r[1]}</b><span>{SC_PB[eid]} · 27 Sep 2026 <a href="#">list</a></span></div>'
                    f'<div class="line"><span class="lvl">National</span><b>{r[2]}</b><span>{SC_PB[eid]} · 27 Sep 2026 <a href="#">list</a></span></div>'
                    "</div>"
                )
            is_open = " open" if eid == open_event else ""
            items.append(
                f'<details class="swim"{is_open}><summary style="grid-template-columns:1fr 56px 56px 64px">'
                f'<span class="race">{label}</span><span class="t" style="font-size:13.5px;text-align:right">{r[0]}</span>'
                f'<span style="text-align:right">{r[1]}</span><span style="text-align:right;color:var(--muted)">{r[2]}</span></summary>{more}</details>'
            )
    body = f"""
<div class="controls">
  <div class="seg"><span class="on">25m</span><span>50m</span></div>
  <span class="spacer"></span>
  <span style="font-size:12px;color:var(--muted)">Girls 10 · 12 months</span>
</div>
<p class="meta">Updated today 05:02 · next update tomorrow</p>
<div class="list">
  <div style="display:grid;grid-template-columns:1fr 56px 56px 64px;gap:6px;padding:6px 10px;background:#f8fafa;font-size:11px;font-weight:700;color:var(--muted);text-transform:uppercase"><span>Event</span><span style="text-align:right">CHE</span><span style="text-align:right">NW</span><span style="text-align:right">NAT</span></div>
  {"".join(items)}
</div>
<p class="mock-note">Mockup · places other than 50 Free Cheshire are illustrative</p>
"""
    return page("Rankings", body, "rankings")


def swimmer_sheet():
    sheet = """
<div class="scrim"></div>
<div class="sheet">
  <div class="grab"></div>
  <h2>Swimmer</h2>
  <div class="field"><input inputmode="numeric" placeholder="Swim England number" value="1820449"><button class="btn">Load</button></div>
  <p class="label">Saved</p>
  <div class="opt"><div><b>Mia Clarke</b><small>1820449 · Warrington Warriors · 2016</small></div><span class="tick">✓</span></div>
  <div class="opt"><div><b>Sam Example</b><small>1234567 · Example SC · 2015</small></div><span class="x">✕</span></div>
  <div class="opt"><div><b>Add from a number above</b><small>Name, club and birth year come from Swim England</small></div></div>
</div>"""
    return page("Swimmer", body_only(swims_page(set())), "swims", sheet)


def season_sheet():
    sheet = """
<div class="scrim"></div>
<div class="sheet">
  <div class="grab"></div>
  <h2>Compare against</h2>
  <div class="opt"><div><b>2027</b><small>Cheshire closes 23 Dec 2026 · NW closes 31 Mar 2027 · age 11</small></div><span class="tick">✓</span></div>
  <div class="opt"><div><b>2028</b><small>Not published yet · age 12 · 2027 times shown as a guide</small></div></div>
</div>"""
    return page("Season", body_only(pbs_page(set())), "pbs", sheet)


def settings_page():
    body = """
<div class="settings-list">
  <div class="opt"><div><b>Meet results link</b><small>Automatic · club live-results page</small></div><span class="x">›</span></div>
  <div class="opt"><div><b>Saved swimmers</b><small>2 saved</small></div><span class="x">›</span></div>
  <div class="opt"><div><b>Rankings update</b><small>Daily at 05:00 · last run 05:02 ✓</small></div><span class="x">›</span></div>
  <div class="opt"><div><b>Lock app</b><small>Asks for the passcode again</small></div><span class="x">›</span></div>
</div>"""
    return page("Settings", body, "")


def body_only(html):
    return html.split("</header>", 1)[1].split('<nav class="tabs">', 1)[0]


OUT = {
    "swims.html": swims_page({"100-backstroke"}),
    "pbs.html": pbs_page(set()),
    "pbs-open.html": pbs_page({"Freestyle", "Backstroke"}),
    "qts.html": qts_page("all"),
    "qts-cheshire.html": qts_page("cheshire"),
    "rankings.html": rankings_page("50-freestyle"),
    "swimmer.html": swimmer_sheet(),
    "season.html": season_sheet(),
    "settings.html": settings_page(),
}

for name, html in OUT.items():
    (HERE / name).write_text(html)
print("wrote", ", ".join(OUT))
