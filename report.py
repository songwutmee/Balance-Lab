"""Self-contained HTML reports. One file, no external assets, opens anywhere."""
from __future__ import annotations

from pathlib import Path

import charts
import gacha

CSS = """
@import url('https://fonts.googleapis.com/css2?family=Space+Mono:ital,wght@0,400;0,700;1,400&display=swap');
* { box-sizing: border-box; margin: 0; padding: 0; }
body {
  min-height: 100vh; background-color: #0F0F0F;
  font-family: 'Space Mono', ui-monospace, 'Cascadia Code', 'Courier New', monospace;
  color: #D9D9D9; line-height: 1.6; display: flex; justify-content: center; padding: 3rem 1rem;
}
.site-main {
  position: relative; z-index: 1; width: 100%; max-width: 60rem;
  background-color: #000; border-radius: 2rem; padding: 3rem 3.25rem;
  box-shadow: 0 20px 50px rgba(0,0,0,0.6);
}
header { text-align: center; margin-bottom: 2.25rem; }
h1 { font-size: 1.9em; color: #F5F5F5; font-weight: 400; text-transform: uppercase; letter-spacing: 0.1em; }
.sub { color: #8a8a8a; font-size: 0.72em; text-transform: uppercase; letter-spacing: 0.06em; margin-top: 0.6rem; }
h2 { font-size: 0.82em; color: #F5F5F5; font-weight: 700; text-transform: uppercase; letter-spacing: 0.08em; margin: 2.2rem 0 0.9rem; }
.cards { display: flex; gap: 0.75rem; flex-wrap: wrap; }
.card {
  background-color: #111; border: 1px solid rgba(255,255,255,0.15); border-radius: 0.5rem;
  padding: 1rem 1.25rem; min-width: 8.5rem; font-size: 0.6em; color: #D9D9D9;
  text-transform: uppercase; letter-spacing: 0.05em;
}
.card b { display: block; font-size: 2.4em; color: #F5F5F5; font-weight: 700; margin-bottom: 0.3rem; letter-spacing: 0; }
.card.accent { border-color: rgba(255,255,255,0.45); }
.card small { color: #777; text-transform: none; letter-spacing: 0; }
.panel { background-color: #0a0a0a; border: 1px solid rgba(255,255,255,0.1); border-radius: 0.5rem; padding: 1.25rem; }
table { width: 100%; border-collapse: collapse; }
th { text-align: left; font-size: 0.58em; text-transform: uppercase; letter-spacing: 0.08em; color: #8a8a8a; font-weight: 700; padding: 0.55rem 0.6rem; border-bottom: 1px solid rgba(255,255,255,0.15); }
td { font-size: 0.72em; color: #D9D9D9; padding: 0.55rem 0.6rem; border-bottom: 1px solid rgba(255,255,255,0.08); }
td.num, th.num { text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }
.name { color: #F5F5F5; }
.up { color: #F5F5F5; } .down { color: #6f6f6f; }
.note { color: #9a9a9a; font-size: 0.68em; line-height: 1.7; margin-top: 0.8rem; }
"""


def _page(title: str, subtitle: str, body: str) -> str:
    return (
        f'<!doctype html><html lang="en"><head><meta charset="utf-8">'
        f'<meta name="viewport" content="width=device-width, initial-scale=1">'
        f'<title>Balance Lab {title}</title><style>{CSS}</style></head><body>'
        f'<main class="site-main">'
        f'<header><h1>Balance Lab</h1><div class="sub">{title} &nbsp;/&nbsp; {subtitle}</div></header>'
        f'{body}</main></body></html>'
    )


def _card(label, value, sub="", accent=False):
    cls = "card accent" if accent else "card"
    sub = f"<small>{sub}</small>" if sub else ""
    return f'<div class="{cls}"><b>{value}</b>{label} {sub}</div>'


def _fmt(n, unit=""):
    return f"{n:,.0f}{unit}" if abs(n) >= 100 else f"{n:,.1f}{unit}"


def write_sim_report(out, banner, sim, target_stats, featured_stats, econ):
    chase = featured_stats or target_stats
    label = "featured copy" if featured_stats else banner.target.name
    cur = banner.currency

    cards = [
        _card("median pulls", chase["median"], f"to {label}", accent=True),
        _card("90th pct", chase["p90"], "unlucky players"),
        _card("99th pct", chase["p99"], "worst 1%"),
        _card(f"mean {cur}", _fmt(chase["mean_cost"]), f"avg to {label}"),
    ]
    if econ:
        cards.append(_card("days to median", _fmt(econ["days_median"]),
                           f"at {_fmt(banner.income_per_day)}/day"))

    arr = sim.get("to_featured", sim["to_target"])
    counts, edges = _hist(arr)
    markers = [("p50", chase["median"]), ("p90", chase["p90"]), ("p99", chase["p99"])]
    hist_svg = charts.histogram(counts, edges, markers)

    rows = [_stat_row(banner.target.name, target_stats, cur)]
    if featured_stats:
        rows.append(_stat_row(f"{banner.featured.name} (with 50/50)", featured_stats, cur))
    table = (
        '<table><tr><th>Outcome</th><th class="num">mean</th><th class="num">median</th>'
        '<th class="num">p90</th><th class="num">p99</th><th class="num">worst</th>'
        f'<th class="num">mean {cur}</th></tr>{"".join(rows)}</table>'
    )

    econ_html = ""
    if econ:
        econ_html = (
            '<h2>Free-to-play pace</h2><div class="panel"><table>'
            '<tr><th>Reach</th><th class="num">cost</th><th class="num">days of saving</th></tr>'
            f'<tr><td>median player</td><td class="num">{_fmt(chase["median_cost"])} {cur}</td>'
            f'<td class="num">{_fmt(econ["days_median"])}</td></tr>'
            f'<tr><td>90th percentile</td><td class="num">{_fmt(chase["p90_cost"])} {cur}</td>'
            f'<td class="num">{_fmt(econ["days_p90"])}</td></tr>'
            f'<tr><td>99th percentile</td><td class="num">{_fmt(chase["p99_cost"])} {cur}</td>'
            f'<td class="num">{_fmt(econ["days_p99"])}</td></tr></table>'
            f'<div class="note">A free player earning {_fmt(banner.income_per_day)} {cur} per day '
            f'waits about {_fmt(econ["days_median"])} days for the median result, '
            f'and {_fmt(econ["days_p99"])} days in the worst 1% of runs.</div></div>'
        )

    body = (
        f'<div class="cards">{"".join(cards)}</div>'
        f'<h2>Pulls to {label} across {sim["players"]:,} players</h2>'
        f'<div class="panel">{hist_svg}</div>'
        f'<h2>Distribution</h2><div class="panel">{table}</div>'
        f'{_odds_section(banner, label)}'
        f'{econ_html}'
    )
    Path(out).write_text(_page("Gacha simulation", banner.name, body), encoding="utf-8")


def _odds_section(banner, label):
    pmf = gacha.featured_pmf(banner) if banner.featured.enabled else gacha.analytic_mean(banner.target)[1]
    worst = pmf.size - 1
    budgets = sorted({max(round(worst * frac / 10) * 10, 10) for frac in (0.25, 0.5, 0.75, 1.0)})

    conf_rows = "".join(
        f'<tr><td>{int(c * 100)}% chance</td>'
        f'<td class="num">{gacha.pulls_for_chance(pmf, c)} pulls</td></tr>'
        for c in (0.5, 0.75, 0.9, 0.99)
    )
    budget_rows = "".join(
        f'<tr><td>{b} pulls</td>'
        f'<td class="num">{gacha.chance_within(pmf, b) * 100:.1f}%</td></tr>'
        for b in budgets
    )
    return (
        f'<h2>Odds by pull budget</h2>'
        '<div class="panel" style="display:flex; gap:24px; flex-wrap:wrap">'
        '<table style="flex:1; min-width:220px">'
        f'<tr><th>To be this sure of the {label}</th><th class="num">save up</th></tr>'
        f'{conf_rows}</table>'
        '<table style="flex:1; min-width:220px">'
        f'<tr><th>With this budget</th><th class="num">chance at {label}</th></tr>'
        f'{budget_rows}</table></div>'
    )


def write_compare_report(out, a, sim_a, stats_a, b, sim_b, stats_b):
    cur = a.currency
    arr_a = sim_a.get("to_featured", sim_a["to_target"])
    arr_b = sim_b.get("to_featured", sim_b["to_target"])
    cdf = charts.cdf_overlay([
        (a.name, charts.SERIES_A, arr_a),
        (b.name, charts.SERIES_B, arr_b),
    ])

    metrics = [
        ("median pulls", "median", ""),
        ("90th percentile", "p90", ""),
        ("99th percentile", "p99", ""),
        ("mean pulls", "mean", ""),
        (f"mean cost ({cur})", "mean_cost", ""),
    ]
    rows = []
    for label, key, _ in metrics:
        va, vb = stats_a[key], stats_b[key]
        delta = vb - va
        if delta == 0:
            change = _fmt(0)
            cls = ""
        else:
            cls = "down" if delta > 0 else "up"
            arrow = "▲" if delta > 0 else "▼"
            change = f"{arrow} {_fmt(abs(delta))}"
        rows.append(
            f'<tr><td>{label}</td><td class="num">{_fmt(va)}</td>'
            f'<td class="num">{_fmt(vb)}</td>'
            f'<td class="num {cls}">{change}</td></tr>'
        )
    table = (
        f'<table><tr><th>Metric</th><th class="num">{a.name}</th>'
        f'<th class="num">{b.name}</th><th class="num">change</th></tr>'
        f'{"".join(rows)}</table>'
    )

    body = (
        '<h2>Pulls to featured, both banners</h2>'
        '<div class="panel"><div class="note" style="margin:0 0 8px">'
        'Each line is the share of players (0 to 1, bottom to top) who have the item '
        'by a given pull count. A line further left means players finish sooner.</div>'
        f'{cdf}</div>'
        f'<h2>Side by side</h2><div class="panel">{table}'
        '<div class="note">A down arrow means fewer pulls or lower cost, which is better for players. '
        'An up arrow means the banner got harder. The change column is the second banner minus the first.</div></div>'
    )
    title = f"{a.name}  vs  {b.name}"
    Path(out).write_text(_page("A/B comparison", title, body), encoding="utf-8")


def write_drops_report(out, table, analysis):
    cur = table.currency
    rows = []
    for r in analysis["rows"]:
        rows.append(
            f'<tr><td class="name">{r["name"]}</td>'
            f'<td class="num">{r["weight"]:g}</td>'
            f'<td class="num">{r["prob"] * 100:.2f}%</td>'
            f'<td class="num">{r["value"]:g}</td>'
            f'<td class="num">{r["pulls_for_one"]:.1f}</td>'
            f'<td class="num">{_fmt(r["cost_for_one"])}</td></tr>'
        )
    cards = [
        _card(f"{cur} per pull", _fmt(analysis["cost_per_pull"]), ""),
        _card("value per pull", _fmt(analysis["ev_per_pull"]), "expected return", accent=True),
        _card("return ratio", f'{analysis["roi"]:.2f}x', "value / cost"),
    ]
    if analysis["pulls_for_all"]:
        cards.append(_card("pulls for full set", _fmt(analysis["pulls_for_all"]), "one of each"))

    table_html = (
        '<table><tr><th>Item</th><th class="num">weight</th><th class="num">drop rate</th>'
        f'<th class="num">value</th><th class="num">pulls for one</th>'
        f'<th class="num">{cur} for one</th></tr>{"".join(rows)}</table>'
    )
    roi = analysis["roi"]
    verdict = ("players get back more than they spend, the table is generous"
               if roi > 1 else "players spend more than they get back on average")
    body = (
        f'<div class="cards">{"".join(cards)}</div>'
        f'<h2>Items</h2><div class="panel">{table_html}'
        f'<div class="note">At a return ratio of {roi:.2f}x, {verdict}.</div></div>'
    )
    Path(out).write_text(_page("Drop table", table.name, body), encoding="utf-8")


def _stat_row(label, s, cur):
    return (
        f'<tr><td>{label}</td><td class="num">{s["mean"]:.1f}</td>'
        f'<td class="num">{s["median"]}</td><td class="num">{s["p90"]}</td>'
        f'<td class="num">{s["p99"]}</td><td class="num">{s["worst"]}</td>'
        f'<td class="num">{_fmt(s["mean_cost"])}</td></tr>'
    )


def _hist(arr, bins=45):
    import numpy as np
    counts, edges = np.histogram(arr, bins=bins)
    return counts, edges
