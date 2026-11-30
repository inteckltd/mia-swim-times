"""Builds the static redesign mockups in this folder.

Design-only. Personal bests and the Percy Mason 2026 swims are Mia's real
published times (checked 30 Nov 2026). County and North West standards come
from data/qualifying-times.json. National times are the 2026 National Summer
Meet cut-offs (last accepted entry). The two older galas and ranking places
other than 50 Free SC Cheshire are illustrative. Seed swimmer names come from
their public Swim England biographies.
Run: python3 docs/mockups/build_mockups.py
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

GALAS = [
    ("Percy Mason Memorial 2026", "Nov", [
        ("100-im", 1, "1:26.11"), ("100-butterfly", 1, "1:30.27"), ("50-butterfly", 1, "37.40"),
        ("200-freestyle", 1, "2:41.31"), ("100-backstroke", 1, "1:26.81"), ("200-im", 1, "3:02.89"),
        ("100-freestyle", 1, "1:14.27"), ("400-freestyle", 1, "5:41.27")]),
    ("Splash 'n Dash 2026", "27 Sep", [
        ("50-freestyle", 1, "35.89"), ("50-backstroke", 2, "40.23"), ("50-breaststroke", 4, "50.71"),
        ("100-freestyle", 2, "1:15.02"), ("200-backstroke", 1, "3:03.38"), ("800-freestyle", 1, "12:11.41")]),
    ("Summer gala 2026", "Jul", [
        ("200-butterfly", 2, "3:29.12"), ("100-butterfly", 3, "1:30.56"), ("400-freestyle", 2, "5:57.91"),
        ("200-im", 2, "3:12.29"), ("100-backstroke", 2, "1:32.80")]),
]

# Swim England National Summer Meet 2026, girls, slowest accepted entry. "via 200" means entry only through the 200.
NAT_F = {
    13: {"50-freestyle": "-", "100-freestyle": "via 200", "200-freestyle": "2:17.11", "400-freestyle": "4:49.43",
         "800-freestyle": "9:54.27", "1500-freestyle": "19:11.08", "50-backstroke": "-", "100-backstroke": "via 200",
         "200-backstroke": "2:35.07", "50-breaststroke": "-", "100-breaststroke": "via 200",
         "200-breaststroke": "2:55.55", "50-butterfly": "-", "100-butterfly": "via 200", "200-butterfly": "2:37.40",
         "200-im": "2:35.56", "400-im": "5:29.15"},
    14: {"50-freestyle": "-", "100-freestyle": "1:02.00", "200-freestyle": "2:14.83", "400-freestyle": "4:43.81",
         "800-freestyle": "9:45.81", "1500-freestyle": "18:50.17", "50-backstroke": "-", "100-backstroke": "1:09.93",
         "200-backstroke": "2:31.24", "50-breaststroke": "-", "100-breaststroke": "1:19.08",
         "200-breaststroke": "2:51.92", "50-butterfly": "-", "100-butterfly": "1:08.53", "200-butterfly": "2:35.03",
         "200-im": "2:32.48", "400-im": "5:25.25"},
}

TURN = {"50-freestyle": 42.245, "100-freestyle": 42.245, "200-freestyle": 43.786, "400-freestyle": 44.233,
        "800-freestyle": 45.525, "1500-freestyle": 46.221, "50-breaststroke": 63.616, "100-breaststroke": 63.616,
        "200-breaststroke": 66.598, "50-butterfly": 38.269, "100-butterfly": 38.269, "200-butterfly": 39.76,
        "50-backstroke": 40.5, "100-backstroke": 40.5, "200-backstroke": 41.98, "200-im": 49.7, "400-im": 55.366}

NEAR = 0.02
YOB = 2016


def cs(text):
    if not text or text[0] not in "0123456789":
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


def own_or_converted(course, eid):
    """The swimmer's time on this course: the real one if it exists, else the other course converted."""
    real = cs((SC_PB if course == "SC" else LC_PB).get(eid))
    if real is not None:
        return real, False
    other = cs((LC_PB if course == "SC" else SC_PB).get(eid))
    return convert(other, "LC" if course == "SC" else "SC", course, eid), True


def best_in(course, eid, allow_converted=True):
    cands = [cs((SC_PB if course == "SC" else LC_PB).get(eid))]
    if allow_converted:
        other = "LC" if course == "SC" else "SC"
        cands.append(convert(cs((SC_PB if other == "SC" else LC_PB).get(eid)), other, course, eid))
    cands = [c for c in cands if c is not None]
    return min(cands) if cands else None


def band_times(level, age):
    std = STANDARDS["county" if level == "county" else "regional"]
    for b in std["bands"]:
        if b["minAge"] <= age <= b["maxAge"]:
            return b["events"]
    return {}


def county(eid, age):
    return cs(band_times("county", age).get(eid))


def regional(eid, age):
    return cs(band_times("regional", age).get(eid))


def national_raw(eid, age):
    return NAT_F[max(13, min(age, 14))].get(eid)


def status(best, target):
    if best is None or target is None:
        return ""
    if best <= target:
        return "ok"
    if best <= target * (1 + NEAR):
        return "near"
    return ""


class View:
    """Which season each level uses, as on a given day."""

    def __init__(self, picked, today):
        self.picked = picked
        self.today = today
        cheshire_active = 2027 if today < "2026-12-24" else 2028
        nw_active = 2027 if today <= "2027-03-31" else 2028
        self.che_season = min(picked, cheshire_active)
        self.nw_season = min(picked, nw_active)
        self.che_star = self.che_season > 2027

    def age(self, season):
        return season - YOB

    def nw_age(self, comparison_age):
        return comparison_age - (self.picked - self.nw_season)

    def notes(self, show_nat=True):
        lines = []
        if self.che_star:
            lines.append(f"* Based on 2027 times. {self.che_season} times not released yet.")
        if show_nat:
            lines.append("* National: 2026 cut-offs. 2027 not released yet.")
        return lines


TODAY = View(2027, "2026-11-30")
JANUARY = View(2028, "2027-01-05")


def bar(view, who=None):
    who = who or f"<b>Mia Clarke</b><small>SE 1820449 · Girls · age {view.age(view.picked)} in {view.picked}</small>"
    return f"""
<header class="bar">
  <a class="who" href="swimmer.html">{who}</a>
  <a class="pill" href="season.html">{view.picked} ▾</a>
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


FETCHING = '<div class="fetching" role="status">Fetching updated times…</div>'


def page(title, body, active, view=TODAY, extra="", who=None):
    return f"""<!doctype html>
<html lang="en-GB"><head><meta charset="utf-8">
<meta name="viewport" content="width=390, initial-scale=1">
<title>{title} · mockup</title>
<link rel="stylesheet" href="mockups.css"></head>
<body><div class="phone">{bar(view, who)}{body}{tabs(active)}</div>{extra}</body></html>
"""


def notes_html(lines):
    return "".join(f'<p class="star-note">{line}</p>' for line in lines)


def mark(value, converted):
    if value is None:
        return '<td class="na">—</td>'
    if converted:
        return f'<td class="conv">≈{fmt(value)}</td>'
    return f'<td class="pb">{fmt(value)}</td>'


def nat_cell(raw, best_real_lc):
    if raw in (None, "-"):
        return '<td class="na">—</td>'
    if raw.startswith("via"):
        return f'<td class="via">{raw}</td>'
    target = cs(raw)
    return f'<td class="{status(best_real_lc, target)}">{raw}</td>'


def pbs_page(view, open_groups, comparison_age=None, note=""):
    age = comparison_age or view.age(view.picked)
    nw_age = view.nw_age(age)
    nat_age = max(13, age)
    groups = []
    for group, events in EVENTS:
        rows = []
        ok_c = ok_n = has_c = has_n = 0
        for eid, label in events:
            if SC_PB.get(eid) is None and LC_PB.get(eid) is None:
                continue
            sc, sc_conv = own_or_converted("SC", eid)
            lc, lc_conv = own_or_converted("LC", eid)
            c_std = county(eid, age)
            n_std = regional(eid, nw_age)
            c_st = status(best_in("SC", eid), c_std)
            n_st = status(best_in("LC", eid), n_std)
            ok_c += c_st == "ok"
            ok_n += n_st == "ok"
            has_c += c_std is not None
            has_n += n_std is not None

            def cell(value, st):
                return f'<td class="{st or ("na" if value is None else "")}">{fmt(value)}</td>'

            rows.append(
                f'<tr><td class="ev">{label}</td>{mark(sc, sc_conv)}{mark(lc, lc_conv)}'
                f'{cell(c_std, c_st)}{cell(n_std, n_st)}{nat_cell(national_raw(eid, nat_age), best_in("LC", eid, False))}</tr>'
            )
        if not rows:
            continue
        chips = (f'<span class="chip{" ok" if ok_c else ""}">CHE {ok_c}/{has_c}</span>'
                 f'<span class="chip{" ok" if ok_n else ""}">NW {ok_n}/{has_n}</span>')
        che_head = "CHE*" if view.che_star else "CHE"
        nw_head = f"NW ’{str(view.nw_season)[2:]}" if view.nw_season != view.che_season else "NW"
        nat_head = f"NAT {nat_age}*" if age < 13 else "NAT*"
        table = (
            f'<table class="grid tight"><thead><tr><th>Event</th><th>25m</th><th>50m</th><th>{che_head}</th>'
            f'<th>{nw_head}</th><th>{nat_head}</th></tr></thead><tbody>{"".join(rows)}</tbody></table>'
        )
        is_open = " open" if group in open_groups else ""
        groups.append(f'<details class="acc"{is_open}><summary>{group}<span class="sum">{chips}</span></summary>{table}</details>')

    body = f"""
<div class="controls">
  <select class="mini"><option>Compare as age {age}</option></select>
  <span class="spacer"></span>
  <div class="legend" style="padding:0"><span><i style="background:var(--good-bg);border:1px solid var(--good)"></i>Got it</span><span><i style="background:var(--close-bg);border:1px solid #d0891f"></i>2%</span><span><b style="color:var(--muted)">≈</b> converted</span></div>
</div>
<div class="card">{"".join(groups)}</div>
{notes_html(view.notes())}
<p class="mock-note">Mockup · real PBs (Swim England, 30 Nov 2026){note}</p>
"""
    return page("PBs", body, "pbs", view)


def swim_more(eid, time, view):
    t = cs(time)
    age = view.age(view.picked)
    c_std = county(eid, age)
    n_std = regional(eid, view.nw_age(age))
    t_lc = convert(t, "SC", "LC", eid)
    star = "*" if view.che_star else ""

    def line(level, std, mine, course, sub="", s=""):
        if std is None:
            return f'<div class="line"><span class="lvl">{level}</span><span class="std">no time</span><span class="gap no">—</span></div>'
        if mine is None:
            return f'<div class="line"><span class="lvl">{level}</span><span class="std">{fmt(std)}{s} {course}</span><span class="gap no">no conversion</span></div>'
        d = mine - std
        if d <= 0:
            g = f'<span class="gap ok">✓ {gap(d)} under</span>'
        else:
            cls = "near" if mine <= std * (1 + NEAR) else "no"
            g = f'<span class="gap {cls}">needs {gap(d)}</span>'
        return f'<div class="line"><span class="lvl">{level}</span><span class="std">{fmt(std)}{s} {course}{sub}</span>{g}</div>'

    return line("Cheshire", c_std, t, "25m", s=star) + line(
        "North West", n_std, t_lc, "50m", f' <span class="sub">(≈{fmt(t_lc)})</span>' if t_lc else ""
    )


def swims_page(open_galas, open_swims, fetching=False):
    sections = []
    for name, when, swims in GALAS:
        items = []
        for eid, place, time in swims:
            cls = f"p{place}" if place <= 3 else ""
            suffix = {1: "st", 2: "nd", 3: "rd"}.get(place, "th")
            pb = '<span class="tag">PB</span>' if time in (SC_PB.get(eid), LC_PB.get(eid)) else '<span></span>'
            is_open = " open" if (name, eid) in open_swims else ""
            items.append(
                f'<details class="swim"{is_open}><summary><span class="pos {cls}">{place}{suffix}</span>'
                f'<span class="race">{LABEL[eid]}</span><span class="t">{time}</span>{pb}</summary>'
                f'<div class="more">{swim_more(eid, time, TODAY)}</div></details>'
            )
        is_open = " open" if name in open_galas else ""
        sections.append(
            f'<details class="acc gala"{is_open}><summary>{name}<span class="sum"><span class="chip">{when}</span>'
            f'<span class="chip">25m · {len(swims)}</span></span></summary>{"".join(items)}</details>'
        )
    body = f"""
{FETCHING if fetching else ""}
<p class="meta" style="padding-top:10px">Last 3 galas · results checked 18:20</p>
<div class="card">{"".join(sections)}</div>
<p class="mock-note">Mockup · Percy Mason 2026 rows are Mia's real results; older galas illustrative</p>
"""
    return page("Swims", body, "swims")


def qts_page(level, age, href_self):
    nat_age = max(13, age)
    rows = []
    for _, events in EVENTS:
        for eid, label in events:
            c = county(eid, age)
            n = regional(eid, age)
            nat = national_raw(eid, nat_age)
            if level == "all":
                if c is None and n is None and nat in (None, "-"):
                    continue
                nat_html = nat_cell(nat, None)
                rows.append(
                    f'<tr><td class="ev">{label}</td><td class="{"na" if c is None else ""}">{fmt(c)}</td>'
                    f'<td class="{"na" if n is None else ""}">{fmt(n)}</td>{nat_html}</tr>'
                )
            elif level == "nat":
                if nat in (None, "-"):
                    continue
                cell = nat_cell(nat, None).replace('<td class="">', '<td class="pb">')
                rows.append(f'<tr><td class="ev">{label}</td>{cell}</tr>')
            elif c is not None:
                rows.append(f'<tr><td class="ev">{label}</td><td class="pb">{fmt(c)}</td></tr>')
    nat_head = f"NAT {nat_age}*" if age < 13 else "NAT 50*"
    if level == "all":
        head = f"<tr><th>Event</th><th>CHE 25</th><th>NW 50</th><th>{nat_head}</th></tr>"
    elif level == "nat":
        head = "<tr><th>Event</th><th>National 50m*</th></tr>"
    else:
        head = "<tr><th>Event</th><th>Cheshire 25m</th></tr>"
    seg = "".join(
        f'<a href="{href}" class="{"on" if key == level else ""}">{name}</a>'
        for key, name, href in [("all", "All", "qts.html"), ("cheshire", "Cheshire", "qts-cheshire.html"),
                                ("nw", "NW", "#"), ("nat", "National", "qts-national-13.html")]
    )
    ages = "".join(f"<option{' selected' if a == age else ''}>Age {a}</option>" for a in range(8, 19))
    show_nat = level in ("all", "nat")
    body = f"""
<div class="controls">
  <select class="mini">{ages}</select>
  <div class="seg"><span class="on">Girls</span><span>Boys</span></div>
  <span class="spacer"></span>
</div>
<div class="controls" style="padding-top:0"><div class="seg">{seg}</div></div>
<div class="card"><table class="grid"><thead>{head}</thead><tbody>{"".join(rows)}</tbody></table></div>
{notes_html(TODAY.notes(show_nat))}
<p class="mock-note">Mockup · 2027 standards · {href_self}</p>
"""
    return page("QTs", body, "qts")


RANKS = {"50-freestyle": ("3rd", "21st", "245th"), "100-freestyle": ("2nd", "14th", "160th"),
         "200-freestyle": ("1st", "9th", "88th"), "400-freestyle": ("1st", "6th", "71st"),
         "800-freestyle": ("1st", "3rd", "22nd"), "50-backstroke": ("4th", "26th", "290th"),
         "100-backstroke": ("2nd", "12th", "131st"), "200-backstroke": ("2nd", "8th", "69th"),
         "50-breaststroke": ("9th", "48th", ">300"), "50-butterfly": ("2nd", "15th", "176th"),
         "100-butterfly": ("1st", "7th", "64th"), "100-im": ("2nd", "11th", "118th"),
         "200-im": ("1st", "8th", "83rd")}


def rankings_first_load():
    rows = "".join(
        f'<div style="display:grid;grid-template-columns:1fr 56px 56px 64px;gap:6px;align-items:center;height:44px;padding:0 10px;border-top:1px solid var(--line)">'
        f'<span class="race">{label}</span><span class="skel"></span><span class="skel"></span><span class="skel"></span></div>'
        for label in ["50 Free", "100 Free", "200 Free", "50 Back", "100 Back", "50 Breast", "50 Fly", "200 IM"]
    )
    body = f"""
{FETCHING}
<div class="controls">
  <div class="seg"><span class="on">25m</span><span>50m</span></div>
  <span class="spacer"></span>
  <span style="font-size:12px;color:var(--muted)">Boys 11 · 12 months</span>
</div>
<p class="meta">First load for this swimmer · about a minute</p>
<div class="list">
  <div style="display:grid;grid-template-columns:1fr 56px 56px 64px;gap:6px;padding:6px 10px;background:#f8fafa;font-size:11px;font-weight:700;color:var(--muted);text-transform:uppercase"><span>Event</span><span style="text-align:right">CHE</span><span style="text-align:right">NW</span><span style="text-align:right">NAT</span></div>
  {rows}
</div>
<p class="mock-note">Mockup · swimmer just added in Settings, first rankings build running</p>
"""
    who = "<b>Logan Dearden</b><small>SE 1742502 · Boys · age 12 in 2027</small>"
    return page("Rankings first load", body, "rankings", TODAY, who=who)


def rankings_page(open_event, fetching=False):
    items = []
    for _, events in EVENTS:
        for eid, label in events:
            r = RANKS.get(eid)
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
    meta = "Showing yesterday 05:02" if fetching else "Updated today 05:02 · next update tomorrow"
    body = f"""
{FETCHING if fetching else ""}
<div class="controls">
  <div class="seg"><span class="on">25m</span><span>50m</span></div>
  <span class="spacer"></span>
  <span style="font-size:12px;color:var(--muted)">Girls 10 · 12 months</span>
</div>
<p class="meta">{meta}</p>
<div class="list">
  <div style="display:grid;grid-template-columns:1fr 56px 56px 64px;gap:6px;padding:6px 10px;background:#f8fafa;font-size:11px;font-weight:700;color:var(--muted);text-transform:uppercase"><span>Event</span><span style="text-align:right">CHE</span><span style="text-align:right">NW</span><span style="text-align:right">NAT</span></div>
  {"".join(items)}
</div>
<p class="mock-note">Mockup · places other than 50 Free Cheshire are illustrative</p>
"""
    return page("Rankings", body, "rankings")


def body_only(html):
    return html.split("</header>", 1)[1].split('<nav class="tabs">', 1)[0]


CURATED = [
    ("Mia Clarke", "1820449", "Warrington Warriors · Girls · 2016", True),
    ("Zach Hill", "1798851", "Warrington Warriors · Boys · 2015", False),
    ("Logan Dearden", "1742502", "Warrington Warriors · Boys · 2015", False),
]


def swimmer_sheet():
    options = "".join(
        f'<div class="opt"><div><b>{name}</b><small>{sub}</small></div>'
        f'<span class="{"tick" if on else "x"}">{"✓" if on else ""}</span></div>'
        for name, _, sub, on in CURATED
    )
    sheet = f"""
<div class="scrim"></div>
<div class="sheet">
  <div class="grab"></div>
  <h2>Swimmer</h2>
  {options}
</div>"""
    return page("Swimmer", body_only(swims_page({GALAS[0][0]}, set())), "swims", TODAY, sheet)


def settings_swimmers_page():
    status = {"1820449": "rankings 05:02 ✓", "1798851": "rankings 05:03 ✓", "1742502": "first build running…"}
    rows = "".join(
        f'<div class="opt"><div><b>{name}</b><small>SE {se} · {status[se]}</small></div><span class="x">✕</span></div>'
        for name, se, _, _ in CURATED
    )
    body = f"""
<p class="meta" style="padding-top:10px">Settings › Swimmers</p>
<div class="settings-list">{rows}</div>
<div class="settings-list" style="padding:12px">
  <p class="label" style="margin-top:0">Add swimmer</p>
  <div class="field"><input inputmode="numeric" placeholder="Swim England number"><button class="btn">Add</button></div>
</div>
<p class="mock-note">Mockup · admin only · name, club, gender and birth year come from the public biography</p>
"""
    return page("Swimmers", body, "")


def season_sheet():
    sheet = """
<div class="scrim"></div>
<div class="sheet">
  <div class="grab"></div>
  <h2>Season</h2>
  <div class="opt"><div><b>2027</b><small>Cheshire until 23 Dec 2026 · NW until 31 Mar 2027 · age 11</small></div><span class="tick">✓</span></div>
  <div class="opt"><div><b>2028</b><small>Cheshire 2027 times* · NW stays 2027 until 31 Mar · age 12</small></div></div>
  <p class="star-note" style="padding:8px 0 0">* 2028 times not released yet.</p>
</div>"""
    return page("Season", body_only(pbs_page(TODAY, set())), "pbs", TODAY, sheet)


def settings_page():
    body = """
<div class="settings-list">
  <div class="opt"><div><b>Meet results link</b><small>Automatic · club live-results page</small></div><span class="x">›</span></div>
  <div class="opt"><div><b>Swimmers</b><small>3 · add or remove (admin)</small></div><span class="x">›</span></div>
  <div class="opt"><div><b>Rankings update</b><small>Daily at 05:00 · last run 05:02 ✓</small></div><span class="x">›</span></div>
  <div class="opt"><div><b>Lock app</b><small>Asks for the passcode again</small></div><span class="x">›</span></div>
</div>"""
    return page("Settings", body, "")


OUT = {
    "swims.html": swims_page({GALAS[0][0]}, {(GALAS[0][0], "100-backstroke")}),
    "pbs.html": pbs_page(TODAY, set()),
    "pbs-open.html": pbs_page(TODAY, {"Freestyle", "Backstroke"}),
    "pbs-age13.html": pbs_page(TODAY, {"Freestyle", "Backstroke"}, 13, " · compared as age 13"),
    "pbs-2028.html": pbs_page(JANUARY, {"Freestyle", "Backstroke"}, None, " · as on 5 Jan 2027, season 2028"),
    "qts.html": qts_page("all", 11, "age 11"),
    "qts-cheshire.html": qts_page("cheshire", 11, "age 11, Cheshire"),
    "qts-national-13.html": qts_page("nat", 13, "age 13, National"),
    "rankings.html": rankings_page("50-freestyle"),
    "rankings-fetching.html": rankings_page(None, fetching=True),
    "rankings-first-load.html": rankings_first_load(),
    "swims-fetching.html": swims_page({GALAS[0][0]}, set(), fetching=True),
    "swimmer.html": swimmer_sheet(),
    "season.html": season_sheet(),
    "settings.html": settings_page(),
    "settings-swimmers.html": settings_swimmers_page(),
}

for name, html in OUT.items():
    (HERE / name).write_text(html)
print("wrote", ", ".join(OUT))
