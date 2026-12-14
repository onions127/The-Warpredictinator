"""Dashboard design variants B-D (A = prototype.html), SAMPLE data only.
Run: PYTHONPATH=. uv run python design/variants.py  -> design/variants/*.html + design/board.html"""
import math
from datetime import date, timedelta
from pathlib import Path

OUT = Path(__file__).resolve().parent
(OUT / "variants").mkdir(exist_ok=True)
TODAY = date(2026, 12, 14)
SAMPLE = '<div class="sample">Sample data for design review. Not a forecast.</div>'

D = {  # one sample state per dyad
    "IRN-ISR": dict(label="Iran–Israel", a="Iran", b="Israel", p=(0.06, 0.21, 0.44), base=(0.04, 0.17, 0.39),
                    active=False, days=189, last="8 Jun 2026 · Israeli strikes on Iranian military sites",
                    window=("23 Dec", "13 Jan"), conf="Low", seed=0),
    "IRN-USA": dict(label="Iran–US", a="Iran", b="the US", p=(0.58, 0.81, 0.92), base=(0.51, 0.77, 0.9),
                    active=True, days=0, last="14 Dec 2026 · IRGC claims strike on Ali Al Salem, Kuwait",
                    window=("15 Dec", "21 Dec"), conf="Medium", seed=3),
}
DRIVERS = [("up", "Material-conflict events between the two states are 2.4 SD above their 90-day norm", "gdelt_daily.z_q4"),
           ("up", "Threat statements in the last 24 h run at 1.8× the daily average", "gdelt_live.n_r13.ratio"),
           ("down", "Six months without a direct strike; quiet spells tend to persist", "days_since_strike")]
CHANGES = ["Israeli cabinet approval of strikes, or a US statement backing them",
           "Airborne traffic over Iran dropping (airspace closing)",
           "Any direct strike resets the regime to active"]
LOG = [("14 Dec 08:00", 0.06, "open"), ("13 Dec 20:00", 0.07, "open"), ("6 Dec 08:00", 0.05, "none"),
       ("2 Jun 08:00", 0.31, "strike"), ("1 Jun 20:00", 0.18, "strike")]
FRESH = [("GDELT events", "11 min", True), ("Travel advisories", "5 h", True), ("Air traffic", "48 min", True),
         ("Brent (EIA)", "6 days", False), ("Wikipedia", "1 day", True), ("Headlines", "42 min", True)]


def pct(p):
    return f"{round(p * 100)}%"


def series(seed, n=365):
    s = []
    for i in range(0, n + 1, 2):
        v = 0.18 + 0.1 * math.sin((i + seed * 40) / 23) + 0.012 * math.sin(i / 5)
        v += 0.45 * math.exp(-((i - 95) / 14) ** 2) + 0.3 * math.exp(-((i - 178) / 5) ** 2)
        if seed:
            v += 0.35 / (1 + math.exp(-(i - 210) / 8))
        s.append((TODAY - timedelta(days=n - i), max(0.01, min(0.97, v))))
    return s


def path(pts, x, y):
    return " ".join(f"{'M' if i == 0 else 'L'}{x(d):.1f},{y(p):.1f}" for i, (d, p) in enumerate(pts))


def page(title, css, body):
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" '
            f'content="width=device-width,initial-scale=1"><title>{title}</title><style>{css}</style></head>'
            f'<body>{SAMPLE}{body}</body></html>')


BASE_CSS = """*{box-sizing:border-box}body{margin:0}.num{font-variant-numeric:tabular-nums}
.sample{text-align:center;font-size:12px;padding:5px;background:#f3dfd4;color:#142023;font-family:system-ui,sans-serif}
svg text{font-family:inherit}a{color:inherit;text-underline-offset:3px}"""

# ---------------------------------------------------------------- B: Ledger
def ledger():
    css = BASE_CSS + """
:root{--bg:#0f1416;--row:#151c1f;--ink:#e6ecea;--ink2:#a3b1b0;--ink3:#7f8f8f;--rule:#263235;--sig:#f08a57;--base:#9fb4b2}
@media (prefers-color-scheme:light){:root{--bg:#f2f4f3;--row:#fff;--ink:#121a1c;--ink2:#4b5a5d;--ink3:#667579;--rule:#d5dcdb;--sig:#b4471b;--base:#2b3a3d}}
html{background:var(--bg);color:var(--ink);font:15px/1.45 system-ui,-apple-system,"Segoe UI",sans-serif}
.w{max-width:1180px;margin:0 auto;padding:16px}
header{display:flex;justify-content:space-between;align-items:baseline;flex-wrap:wrap;gap:8px;padding-bottom:12px;border-bottom:1px solid var(--rule)}
header b{font-weight:650}header span{color:var(--ink3);font-size:13px}
table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}
.led th{font-size:12px;font-weight:600;color:var(--ink3);text-align:right;padding:10px 10px 6px;border-bottom:1px solid var(--rule)}
.led th:first-child,.led td:first-child{text-align:left}
.led td{background:var(--row);padding:14px 10px;border-bottom:1px solid var(--rule);text-align:right;vertical-align:top}
.led .dy{font-weight:650;font-size:16px}.led .rg{display:block;font-size:12px;color:var(--ink3);font-weight:400;margin-top:2px}
.led .rg.on{color:var(--sig);font-weight:600}
.p{font-size:22px;font-weight:650;letter-spacing:-.02em;display:block}
.b{font-size:12px;color:var(--ink3)}.bar{display:block;height:3px;background:var(--rule);margin-top:6px;position:relative}
.bar i{position:absolute;left:0;top:0;bottom:0;background:var(--sig)}.bar u{position:absolute;top:-3px;width:2px;height:9px;background:var(--base)}
.cols{display:grid;gap:24px;margin-top:28px}@media(min-width:860px){.cols{grid-template-columns:1fr 1fr}}
h2{font-size:13px;font-weight:650;color:var(--ink2);margin:0 0 8px;text-transform:none}
.dr{margin:0;padding:0;list-style:none}.dr li{padding:7px 0;border-bottom:1px solid var(--rule);font-size:14px}
.dr li em{font-style:normal;color:var(--sig);font-weight:700;margin-right:6px}.dr li em.dn{color:var(--ink3)}
.dr code{display:block;color:var(--ink3);font:12px ui-monospace,Consolas,monospace}
.chart{width:100%;height:auto}.chart .g{stroke:var(--rule)}.chart text{fill:var(--ink3);font-size:13px}
.small{font-size:12px;color:var(--ink3)}.sm td,.sm th{padding:6px 8px 6px 0;border-bottom:1px solid var(--rule);font-size:13px;text-align:left}
.hit{color:var(--sig);font-weight:600}.scroll{overflow-x:auto}
@media(max-width:640px){.led .hide{display:none}.p{font-size:19px}}"""
    rows = ""
    for k, d in D.items():
        cells = "".join(
            f'<td><span class="p num">{pct(p)}</span><span class="b num">base {pct(b)}</span>'
            f'<span class="bar"><i style="width:{p*100:.0f}%"></i><u style="left:{b*100:.0f}%"></u></span></td>'
            for p, b in zip(d["p"], d["base"]))
        rg = f'<span class="rg on">Active · strike today</span>' if d["active"] else f'<span class="rg">Quiet · {d["days"]} days</span>'
        rows += (f'<tr><td><span class="dy">{d["label"]}</span>{rg}</td>{cells}'
                 f'<td class="hide num">{d["window"][0]}–{d["window"][1]}</td><td class="hide">{d["conf"]}</td></tr>')
    w, h, pl = 1100, 200, 34
    start = TODAY - timedelta(days=365)
    x = lambda dt: pl + (dt - start).days / 365 * (w - pl - 60)
    y = lambda p: 10 + (1 - p) * (h - 34)
    svg = f'<svg class="chart" viewBox="0 0 {w} {h}" role="img" aria-label="30-day estimate, both dyads, past year">'
    for p in (0, .5, 1):
        svg += f'<line class="g" x1="{pl}" x2="{w-60}" y1="{y(p)}" y2="{y(p)}"/><text x="{pl-6}" y="{y(p)+3}" text-anchor="end">{int(p*100)}%</text>'
    for (k, d), col in zip(D.items(), ("var(--base)", "var(--sig)")):
        pts = series(d["seed"])
        svg += f'<path d="{path(pts, x, y)}" fill="none" stroke="{col}" stroke-width="2"/>'
        svg += f'<text x="{x(pts[-1][0])+6}" y="{y(pts[-1][1])+4}" style="fill:{col};font-weight:600;font-size:12px">{d["label"]}</text>'
    svg += "</svg>"
    dr = "".join(f'<li><em class="{"" if s=="up" else "dn"}">{"▲" if s=="up" else "▼"}</em>{t}<code>{f}</code></li>' for s, t, f in DRIVERS)
    log = "".join(f'<tr><td class="num">{m}</td><td>Iran–Israel</td><td class="num">{pct(p)}</td><td>'
                  + ('<span class="hit">Strike</span>' if o == "strike" else "None" if o == "none" else '<span class="small">open</span>')
                  + "</td></tr>" for m, p, o in LOG)
    fresh = " · ".join(f'{n} <b class="num" style="font-weight:600;color:{"inherit" if ok else "var(--sig)"}">{a}</b>' for n, a, ok in FRESH)
    body = f"""<div class="w"><header><b>OSINT Iran</b><span>Estimates of a direct state-on-state strike. Not predictions.</span></header>
<div class="scroll"><table class="led"><thead><tr><th>Dyad</th><th>7 days</th><th>30 days</th><th>90 days</th><th class="hide">Likely window</th><th class="hide">Confidence</th></tr></thead><tbody>{rows}</tbody></table></div>
<section style="margin-top:28px"><h2>30-day estimate, past year</h2>{svg}</section>
<div class="cols"><section><h2>Iran–Israel · why</h2><ul class="dr">{dr}</ul></section><section><h2>Iran–US · why</h2><ul class="dr">{dr}</ul></section></div>
<div class="cols"><section><h2>Track record</h2><p class="small" style="margin:0 0 6px">42 scored · Brier 0.071 vs base 0.083</p><table class="sm"><tbody>{log}</tbody></table></section>
<section><h2>Sources</h2><p class="small" style="line-height:1.9">{fresh}</p></section></div></div>"""
    return page("B · Ledger", css, body)


# ---------------------------------------------------------------- C: Timeline
def timeline():
    d = D["IRN-ISR"]
    css = BASE_CSS + """
:root{--bg:#f6f7f8;--ink:#15191e;--ink2:#4a535c;--ink3:#6a737c;--rule:#d8dde2;--sig:#2453a6;--sig2:#dfe7f5;--strike:#b4471b}
@media (prefers-color-scheme:dark){:root{--bg:#0e1116;--ink:#e7ebf0;--ink2:#a9b2bd;--ink3:#8893a0;--rule:#28303a;--sig:#86a8ea;--sig2:#1b2638;--strike:#ef8a5a}}
html{background:var(--bg);color:var(--ink);font:16px/1.5 system-ui,-apple-system,"Segoe UI",sans-serif}
.w{max-width:1120px;margin:0 auto;padding:16px 16px 48px}
header{display:flex;gap:20px;align-items:baseline;flex-wrap:wrap;border-bottom:1px solid var(--rule);padding-bottom:12px}
header b{font-weight:650}header a{color:var(--ink2);text-decoration:none}header a[aria-current]{color:var(--ink);box-shadow:0 2px 0 var(--sig)}
h1{font-size:clamp(22px,2.4vw,30px);letter-spacing:-.02em;line-height:1.2;margin:24px 0 4px;font-weight:650}
.sub{color:var(--ink2);margin:0 0 18px}
.tl{width:100%;height:auto;display:block}.tl .g{stroke:var(--rule)}.tl text{fill:var(--ink3);font-size:15px}
.tl .now{stroke:var(--ink);stroke-width:1.5}.tl .lbl{fill:var(--ink);font-size:18px;font-weight:650}
.key{display:flex;gap:18px;flex-wrap:wrap;font-size:13px;color:var(--ink2);margin-top:6px}
.key i{display:inline-block;width:18px;height:0;border-top:2px solid var(--sig);vertical-align:middle;margin-right:6px}
.key i.d{border-top-style:dashed;border-color:var(--ink3)}.key i.win{height:10px;border:0;background:var(--sig2)}
.key i.s{width:2px;height:12px;border:0;background:var(--strike)}
.cols{display:grid;gap:28px;margin-top:32px}@media(min-width:860px){.cols{grid-template-columns:1fr 1fr 1fr}}
h2{font-size:15px;margin:0 0 8px;font-weight:650}ul{margin:0;padding-left:18px}li{padding:3px 0}
.small{font-size:13px;color:var(--ink3)}table{width:100%;border-collapse:collapse;font-size:14px;font-variant-numeric:tabular-nums}
td{padding:6px 6px 6px 0;border-bottom:1px solid var(--rule)}.hit{color:var(--strike);font-weight:600}"""
    w, h = 1080, 300
    pl, pr, pt, pb = 40, 20, 20, 40
    past, fut = 120, 90
    x = lambda days: pl + (days + past) / (past + fut) * (w - pl - pr)  # days relative to today
    y = lambda p: pt + (1 - p) * (h - pt - pb)
    s = f'<svg class="tl" viewBox="0 0 {w} {h}" role="img" aria-label="Past strikes and the cumulative chance of a strike over the next 90 days">'
    for p in (0, .25, .5, .75, 1):
        s += f'<line class="g" x1="{pl}" x2="{w-pr}" y1="{y(p)}" y2="{y(p)}"/><text x="{pl-6}" y="{y(p)+4}" text-anchor="end">{int(p*100)}%</text>'
    ws, we = 9, 30
    s += f'<rect x="{x(ws)}" y="{pt}" width="{x(we)-x(ws)}" height="{h-pt-pb}" fill="var(--sig2)"/>'
    s += f'<text x="{(x(ws)+x(we))/2}" y="{pt+14}" text-anchor="middle" style="fill:var(--sig);font-weight:600">most likely</text>'
    hist = [(dd, p) for dd, p in series(0) if (TODAY - dd).days <= past]
    s += f'<path d="{path([(-(TODAY-dd).days, p) for dd, p in hist], x, y)}" fill="none" stroke="var(--ink3)" stroke-width="1.5"/>'
    for k in (-189, -190):
        s += f'<line x1="{x(k)}" x2="{x(k)}" y1="{h-pb}" y2="{h-pb+8}" stroke="var(--strike)" stroke-width="3"/>'
    p7, p30, p90 = d["p"]
    b7, b30, b90 = d["base"]
    pts = [(0, 0), (7, p7), (30, p30), (90, p90)]
    bpts = [(0, 0), (7, b7), (30, b30), (90, b90)]
    s += f'<path d="{path(bpts, x, y)}" fill="none" stroke="var(--ink3)" stroke-width="1.5" stroke-dasharray="5 4"/>'
    s += f'<path d="{path(pts, x, y)}" fill="none" stroke="var(--sig)" stroke-width="2.5"/>'
    for t, p in pts[1:]:
        s += f'<circle cx="{x(t)}" cy="{y(p)}" r="4.5" fill="var(--sig)"/><text class="lbl" x="{x(t)}" y="{y(p)-10}" text-anchor="middle">{pct(p)}</text>'
    s += f'<line class="now" x1="{x(0)}" x2="{x(0)}" y1="{pt}" y2="{h-pb}"/>'
    for t, lab in ((-120, "Aug"), (-60, "Oct"), (0, "Today"), (7, "+7 d"), (30, "+30 d"), (90, "+90 d")):
        s += f'<text x="{x(t)}" y="{h-pb+24}" text-anchor="middle">{lab}</text>'
    s += f'<text x="{x(-60)}" y="{pt+14}" text-anchor="middle">what happened</text><text x="{x(55)}" y="{h-pb-10}" text-anchor="middle">what might</text></svg>'
    dr = "".join(f"<li>{t}</li>" for _, t, _ in DRIVERS)
    ch = "".join(f"<li>{c}</li>" for c in CHANGES)
    log = "".join(f'<tr><td>{m}</td><td>{pct(p)}</td><td>' + ('<span class="hit">Strike</span>' if o == "strike" else "None" if o == "none" else '<span class="small">open</span>') + "</td></tr>" for m, p, o in LOG)
    body = f"""<div class="w"><header><b>OSINT Iran</b><a href="#" aria-current="page">Iran–Israel</a><a href="#">Iran–US</a></header>
<h1>When could Iran and Israel next strike each other directly?</h1>
<p class="sub">Quiet for {d['days']} days. Estimated chance climbs to {pct(p30)} within 30 days and {pct(p90)} within 90; most likely {d['window'][0]}–{d['window'][1]}. Confidence {d['conf'].lower()}.</p>
{s}<p class="key"><span><i></i>Estimate</span><span><i class="d"></i>Baseline (no AI)</span><span><i class="win"></i>Most likely window</span><span><i class="s"></i>Strike day</span></p>
<div class="cols"><section><h2>Pushing it</h2><ul>{dr}</ul></section><section><h2>Would change the call</h2><ul>{ch}</ul></section>
<section><h2>Track record</h2><p class="small">42 scored · Brier 0.071 vs 0.083 base</p><table>{log}</table></section></div></div>"""
    return page("C · Timeline", css, body)


# ---------------------------------------------------------------- D: Plain brief
def brief():
    d = D["IRN-ISR"]
    css = BASE_CSS + """
:root{--bg:#fbfbfa;--ink:#1b1d24;--ink2:#4c5160;--ink3:#6b7080;--rule:#e1e2e6;--sig:#b4471b;--empty:#dfe1e6;--base:#1b1d24}
@media (prefers-color-scheme:dark){:root{--bg:#121318;--ink:#ecedf1;--ink2:#b3b6c2;--ink3:#8f93a1;--rule:#2a2c35;--sig:#ef8a5a;--empty:#2c2f39;--base:#ecedf1}}
html{background:var(--bg);color:var(--ink);font:17px/1.55 system-ui,-apple-system,"Segoe UI",sans-serif}
.w{max-width:980px;margin:0 auto;padding:16px 18px 56px}
header{display:flex;gap:20px;align-items:baseline;flex-wrap:wrap;padding-bottom:10px;border-bottom:1px solid var(--rule);font-size:15px}
header a{text-decoration:none;color:var(--ink2)}header a[aria-current]{color:var(--ink);font-weight:600}
.lead{display:grid;gap:28px;align-items:center;margin:32px 0 8px}@media(min-width:780px){.lead{grid-template-columns:240px 1fr}}
.dots{display:grid;grid-template-columns:repeat(10,1fr);gap:5px;width:240px;max-width:100%}
.dots i{aspect-ratio:1;border-radius:50%;background:var(--empty)}.dots i.on{background:var(--sig)}
.dots i.bl{box-shadow:inset 0 0 0 2px var(--base)}
.big{font-size:clamp(28px,4vw,44px);line-height:1.12;letter-spacing:-.025em;font-weight:650;margin:0}
.big b{color:var(--sig)}.lead p.s{color:var(--ink2);margin:10px 0 0;max-width:60ch}
.other{display:flex;gap:28px;flex-wrap:wrap;margin:22px 0 0;color:var(--ink2);font-size:15px}.other b{color:var(--ink);font-size:20px}
h2{font-size:19px;letter-spacing:-.01em;margin:40px 0 10px;font-weight:650}
ul{margin:0;padding-left:20px;max-width:68ch}li{padding:4px 0}
.cal{display:flex;gap:20px;flex-wrap:wrap;align-items:flex-end}.cal div{text-align:center;font-size:13px;color:var(--ink3)}
.cal span{display:block;width:44px;background:var(--empty);position:relative;margin:0 auto 6px;border-radius:3px 3px 0 0}
.cal span i{position:absolute;left:0;right:0;bottom:0;background:var(--sig);border-radius:3px 3px 0 0}
.small{font-size:14px;color:var(--ink3)}"""
    n30, nb = round(d["p"][1] * 100), round(d["base"][1] * 100)
    dots = "".join(f'<i class="{"on" if i < n30 else ""}{" bl" if i == nb - 1 else ""}"></i>' for i in range(100))
    dr = "".join(f"<li>{t}.</li>" for _, t, _ in DRIVERS)
    ch = "".join(f"<li>{c}.</li>" for c in CHANGES)
    cal = "".join(f'<div><span style="height:90px"><i style="height:{o*90:.0f}px"></i></span>said {lab}<br>happened {round(o*100)}%</div>'
                  for lab, o in (("~5%", .04), ("~20%", .23), ("~50%", .44), ("~80%", .86)))
    body = f"""<div class="w"><header><b>OSINT Iran</b><a href="#" aria-current="page">Iran and Israel</a><a href="#">Iran and the US</a><a href="#" style="margin-left:auto">How this works</a></header>
<div class="lead"><div class="dots" role="img" aria-label="{n30} of 100 dots filled">{dots}</div>
<div><p class="big">About <b>{n30} in 100</b> chance of a direct Iran–Israel strike in the next 30 days.</p>
<p class="s">That is a little above what the statistics alone say ({nb} in 100, the outlined dot). The last direct strike was {d['days']} days ago. If one comes, the most likely time is {d['window'][0]} to {d['window'][1]}. We are not very sure about this.</p>
<p class="other"><span>Next 7 days <b>{pct(d['p'][0])}</b></span><span>Next 90 days <b>{pct(d['p'][2])}</b></span></p></div></div>
<h2>What is pushing the number</h2><ul>{dr}</ul>
<h2>What would change it</h2><ul>{ch}</ul>
<h2>Is this any good?</h2><p class="small" style="max-width:62ch;margin:0 0 14px">When we said about 20%, a strike followed 23% of the time. 42 forecasts scored so far, slightly better than guessing the average rate.</p><div class="cal">{cal}</div>
<p class="small" style="margin-top:36px">An estimate from public data. Often wrong. Not for safety or travel decisions.</p></div>"""
    return page("D · Plain brief", css, body)


def board():
    items = [("A", "Scale", "prototype.html", "Each window is a mark on one shared 0–100% ruler with the no-AI baseline beside it. Balanced analyst view."),
             ("B", "Ledger", "variants/b-ledger.html", "Both dyads on one dense screen, dark by default. Numbers first, comparison across dyads, built for a 5-second glance."),
             ("C", "Timeline", "variants/c-timeline.html", "Time is the axis: past strikes on the left, the cumulative chance over the next 90 days on the right, likely window shaded."),
             ("D", "Plain brief", "variants/d-brief.html", "Written for a stranger: '21 in 100', a 100-dot picture, plain-language reasons, and 'is this any good?'.")]
    from html import escape
    doc = lambda src: escape((OUT / src).read_text(encoding="utf-8"), quote=True)  # srcdoc: works from file:// and previews
    cards = "".join(f"""<section><h2>{k} · {n}</h2><p>{t}</p><div class="pair">
<figure><iframe srcdoc="{doc(src)}" title="{k} desktop" class="dk"></iframe><figcaption>Desktop</figcaption></figure>
<figure><iframe srcdoc="{doc(src)}" title="{k} phone" class="ph"></iframe><figcaption>Phone</figcaption></figure></div>
<p class="f">File: design/{src}</p></section>""" for k, n, src, t in items)
    css = """body{margin:0;font:15px/1.5 system-ui,sans-serif;background:#e9ecec;color:#142023}.w{max-width:1400px;margin:0 auto;padding:20px}
h1{font-size:22px;margin:0 0 4px}section{background:#fff;border-radius:8px;padding:16px;margin-top:18px}h2{margin:0;font-size:18px}
p{margin:4px 0 12px;color:#44555a}.pair{display:flex;gap:16px;align-items:flex-start;overflow-x:auto}figure{margin:0}
figcaption{font-size:12px;color:#5f6f73;margin-top:4px}iframe{border:1px solid #c9d2d1;border-radius:6px;background:#fff}
.dk{width:1280px;height:820px;transform:scale(.62);transform-origin:0 0;margin:0 -486px -311px 0}
.ph{width:375px;height:760px;transform:scale(.68);transform-origin:0 0;margin:0 -120px -243px 0}"""
    html = (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Design directions</title><style>{css}</style></head>'
            f'<body><div class="w"><h1>Dashboard directions (sample data)</h1><p>Pick one, or name parts to combine: e.g. "C\'s timeline with D\'s wording".</p>{cards}</div></body></html>')
    (OUT / "board.html").write_text(html, encoding="utf-8")


if __name__ == "__main__":
    (OUT / "variants" / "b-ledger.html").write_text(ledger(), encoding="utf-8")
    (OUT / "variants" / "c-timeline.html").write_text(timeline(), encoding="utf-8")
    (OUT / "variants" / "d-brief.html").write_text(brief(), encoding="utf-8")
    board()
    print("design/board.html")
