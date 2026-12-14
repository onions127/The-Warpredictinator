"""Round 2: A (scale) + D (plain brief). Big clear numbers; long text behind <details>.
Run: PYTHONPATH=. uv run python design/round2.py -> design/round2/*.html + design/board2.html"""
import sys
from datetime import timedelta
from html import escape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from variants import CHANGES, D, DRIVERS, FRESH, LOG, SAMPLE, TODAY, path, pct, series  # noqa: E402

OUT = Path(__file__).resolve().parent
(OUT / "round2").mkdir(exist_ok=True)

CSS = """
:root{--bg:#eef1f0;--panel:#f8faf9;--ink:#142023;--ink2:#44555a;--ink3:#5f6f73;--rule:#c9d2d1;--rule2:#dde3e2;
--sig:#b4471b;--sig-soft:#f3dfd4;--empty:#d9e0df;--base:#142023;--ok:#2f6b4f}
@media (prefers-color-scheme:dark){:root{--bg:#101719;--panel:#162023;--ink:#e4ebea;--ink2:#aab8b7;--ink3:#8d9d9c;
--rule:#2f3d40;--rule2:#22302f;--sig:#ef8a5a;--sig-soft:#3a2419;--empty:#26383b;--base:#e4ebea;--ok:#7cc4a0}}
*{box-sizing:border-box}html{background:var(--bg);color:var(--ink);font:16px/1.5 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
body{margin:0}.num{font-variant-numeric:tabular-nums}a{color:inherit;text-underline-offset:3px}
::selection{background:var(--sig-soft)}:focus-visible{outline:2px solid var(--sig);outline-offset:2px}
.sample{text-align:center;font-size:12px;padding:5px;background:var(--sig-soft)}
.w{max-width:1040px;margin:0 auto;padding:16px 16px 48px}
.top{display:flex;gap:8px 22px;align-items:baseline;flex-wrap:wrap;border-bottom:1px solid var(--rule);padding-bottom:12px}
.top b{font-weight:650}.top nav{display:flex;gap:18px}.top nav a{text-decoration:none;color:var(--ink2);border-bottom:2px solid transparent}
.top nav a[aria-current]{color:var(--ink);border-color:var(--sig)}.top .m{margin-left:auto;font-size:13px;color:var(--ink3)}
h1{font-size:clamp(20px,1.2rem + 1vw,26px);line-height:1.25;letter-spacing:-.015em;font-weight:650;margin:22px 0 6px;text-wrap:balance}
.regime{display:flex;gap:8px;align-items:center;flex-wrap:wrap;color:var(--ink2);font-size:15px}
.badge{font-size:12px;font-weight:650;letter-spacing:.04em;text-transform:uppercase;padding:2px 8px;border-radius:3px;border:1px solid var(--rule)}
.badge.on{background:var(--sig);border-color:var(--sig);color:#fff}
.big{font-size:clamp(56px,9vw,96px);line-height:1;font-weight:700;letter-spacing:-.04em}
.big small{font-size:.4em;letter-spacing:-.01em;font-weight:600;margin-left:2px}
.lab{font-size:15px;color:var(--ink2);font-weight:500}.bl{font-size:14px;color:var(--ink3)}
.oneline{font-size:17px;max-width:62ch;margin:18px 0 0}.oneline b{color:var(--sig)}
.scale{position:relative;height:26px;margin-top:10px}
.scale::before{content:"";position:absolute;left:0;right:0;top:50%;height:2px;background:var(--rule)}
.scale .f{position:absolute;left:0;top:calc(50% - 3px);height:6px;background:var(--sig-soft);border-radius:3px}
.scale .e{position:absolute;top:2px;width:4px;height:22px;margin-left:-2px;background:var(--sig);border-radius:2px}
.scale .b{position:absolute;top:6px;width:10px;height:14px;margin-left:-5px;border:2px solid var(--base);border-radius:2px}
.dots{display:grid;grid-template-columns:repeat(10,1fr);gap:4px;width:100%;max-width:230px}
.dots i{aspect-ratio:1;border-radius:50%;background:var(--empty)}.dots i.on{background:var(--sig)}.dots i.bo{box-shadow:inset 0 0 0 2px var(--base)}
.key{display:flex;gap:16px;flex-wrap:wrap;font-size:13px;color:var(--ink2);margin-top:12px}
.key i{display:inline-block;vertical-align:-2px;margin-right:6px}.key .ke{width:4px;height:14px;background:var(--sig);border-radius:2px}
.key .kb{width:10px;height:12px;border:2px solid var(--base);border-radius:2px}
.facts{display:flex;gap:6px 28px;flex-wrap:wrap;margin-top:18px;font-size:15px}.facts span{color:var(--ink2)}.facts b{font-weight:600}
details{border-top:1px solid var(--rule);padding:4px 0}details:last-of-type{border-bottom:1px solid var(--rule)}
summary{cursor:pointer;list-style:none;display:flex;justify-content:space-between;align-items:center;padding:12px 0;font-weight:600}
summary::-webkit-details-marker{display:none}summary::after{content:"";width:8px;height:8px;border-right:2px solid var(--ink3);
border-bottom:2px solid var(--ink3);transform:rotate(45deg);transition:transform .2s ease-out;margin-right:4px}
details[open] summary::after{transform:rotate(-135deg)}summary span{font-weight:400;color:var(--ink3);font-size:14px;margin-left:auto;margin-right:14px}
details>div{padding:0 0 16px;max-width:68ch}details ul{margin:0;padding-left:18px}details li{padding:3px 0}
code{font:12px ui-monospace,Consolas,monospace;color:var(--ink3)}
table{width:100%;border-collapse:collapse;font-size:14px;font-variant-numeric:tabular-nums}td{padding:6px 8px 6px 0;border-bottom:1px solid var(--rule2)}
.hit{color:var(--sig);font-weight:600}.stale{color:var(--sig)}.ok{color:var(--ok)}
.chart{width:100%;height:auto;display:block}.chart .g{stroke:var(--rule2)}.chart text{fill:var(--ink3);font-size:12px}
.more{margin-top:30px}.foot{margin-top:28px;font-size:13px;color:var(--ink3)}
"""


def head(dyad):
    d = D[dyad]
    nav = "".join(f'<a href="#"{" aria-current=page" if k == dyad else ""}>{v["label"]}</a>' for k, v in D.items())
    reg = (f'<span class="badge on">Active</span>Direct strike today · {escape(d["last"].split(" · ")[1])}' if d["active"]
           else f'<span class="badge">Quiet</span>Last direct strike {d["days"]} days ago')
    return (f'<header class="top"><b>OSINT Iran</b><nav aria-label="Dyads">{nav}</nav>'
            f'<span class="m">Estimates, not predictions</span></header>'
            f'<h1>Chance of a direct {d["label"]} strike</h1><p class="regime">{reg}</p>')


def scale(p, b):
    return (f'<div class="scale" aria-hidden="true"><span class="f" style="width:{p*100:.0f}%"></span>'
            f'<span class="b" style="left:{b*100:.0f}%"></span><span class="e" style="left:{p*100:.0f}%"></span></div>')


def dots(p, b, cls="dots"):
    n, nb = round(p * 100), round(b * 100)
    return (f'<div class="{cls}" role="img" aria-label="{n} of 100">'
            + "".join(f'<i class="{"on" if i < n else ""}{" bo" if i == nb - 1 else ""}"></i>' for i in range(100)) + "</div>")


def oneline(d):
    n, nb = round(d["p"][1] * 100), round(d["base"][1] * 100)
    cmp = "a little above" if n > nb + 1 else "a little below" if n < nb - 1 else "about the same as"
    return (f'<p class="oneline">About <b>{n} in 100</b> within 30 days, {cmp} the statistics alone ({nb} in 100). '
            f'Most likely {d["window"][0]}–{d["window"][1]}. Confidence {d["conf"].lower()}.</p>')


def chart(d):
    w, h, pl = 900, 170, 34
    start = TODAY - timedelta(days=365)
    x = lambda dt: pl + (dt - start).days / 365 * (w - pl - 8)
    y = lambda p: 8 + (1 - p) * (h - 30)
    s = f'<svg class="chart" viewBox="0 0 {w} {h}" role="img" aria-label="30-day estimate over the past year">'
    for p in (0, .5, 1):
        s += f'<line class="g" x1="{pl}" x2="{w-8}" y1="{y(p)}" y2="{y(p)}"/><text x="{pl-6}" y="{y(p)+4}" text-anchor="end">{int(p*100)}%</text>'
    s += f'<path d="{path(series(d["seed"]), x, y)}" fill="none" stroke="var(--sig)" stroke-width="2"/></svg>'
    return s


def more(d):
    dr = "".join(f'<li>{"Raises" if s == "up" else "Lowers"}: {t}. <code>{f}</code></li>' for s, t, f in DRIVERS)
    ch = "".join(f"<li>{c}</li>" for c in CHANGES)
    log = "".join(f'<tr><td>{m}</td><td>{pct(p)}</td><td>' + ('<span class="hit">Strike</span>' if o == "strike" else
                  "None" if o == "none" else "Open") + "</td></tr>" for m, p, o in LOG)
    fr = "".join(f'<tr><td>{n}</td><td>{a}</td><td class="{"ok" if ok else "stale"}">{"OK" if ok else "Lags at source"}</td></tr>'
                 for n, a, ok in FRESH)
    return f"""<div class="more">
<details><summary>Why this number<span>3 drivers</span></summary><div><ul>{dr}</ul></div></details>
<details><summary>What would change it</summary><div><ul>{ch}</ul></div></details>
<details><summary>Past year<span>30-day estimate</span></summary><div style="max-width:none">{chart(d)}</div></details>
<details><summary>Is this any good?<span>Brier 0.071 vs 0.083</span></summary><div><p style="margin:0 0 8px">42 forecasts scored. Slightly better than always guessing the average rate.</p><table>{log}</table></div></details>
<details><summary>Sources<span>1 lagging</span></summary><div><table>{fr}</table></div></details>
<details><summary>How this works</summary><div><p style="margin:0">Public data is counted by plain code into a statistical estimate (the outlined mark). One AI step reads those counts and may adjust the number, explaining why. If the AI is unavailable, the statistical estimate is shown.</p></div></details>
</div><p class="foot">An estimate from public data. Often wrong. Not for safety or travel decisions.</p>"""


def page(title, body, extra=""):
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{title}</title><style>{CSS}{extra}</style></head><body>{SAMPLE}<div class="w">{body}</div></body></html>')


KEY = '<p class="key"><span><i class="ke"></i>Estimate</span><span><i class="kb"></i>Statistics alone (no AI)</span></p>'


def e_row(dyad="IRN-ISR"):
    """E: three equal big numbers in a row, each with its ruler."""
    d = D[dyad]
    extra = """.row{display:grid;grid-template-columns:repeat(3,1fr);gap:28px;margin-top:22px}
@media(max-width:620px){.row{grid-template-columns:1fr;gap:18px}.row>div{display:grid;grid-template-columns:auto 1fr;column-gap:16px;align-items:end}
.row .big{font-size:60px;grid-row:span 2}.row .scale{grid-column:1/-1}}"""
    cells = "".join(f'<div><span class="lab">within {h} days</span><div class="big num">{round(p*100)}<small>%</small></div>'
                    f'<span class="bl num">statistics alone {pct(b)}</span>{scale(p, b)}</div>'
                    for h, p, b in zip((7, 30, 90), d["p"], d["base"]))
    return page("E · Three big numbers", head(dyad) + f'<div class="row">{cells}</div>{KEY}{oneline(d)}{more(d)}', extra)


def f_hero(dyad="IRN-ISR"):
    """F: 30-day hero with the 100-dot picture; 7 and 90 as big secondaries."""
    d = D[dyad]
    extra = """.hero{display:grid;grid-template-columns:230px 1fr;gap:28px;align-items:center;margin-top:22px}
.side{display:flex;gap:36px;margin-top:20px}.side .big{font-size:clamp(40px,6vw,56px)}
@media(max-width:620px){.hero{grid-template-columns:1fr;gap:16px}.dots{max-width:180px}}"""
    p7, p30, p90 = d["p"]
    b7, b30, b90 = d["base"]
    return page("F · Dots hero", head(dyad) + f"""<div class="hero">{dots(p30, b30)}<div><span class="lab">within 30 days</span>
<div class="big num">{round(p30*100)}<small>%</small></div><span class="bl num">about {round(p30*100)} in 100 · statistics alone {pct(b30)}</span>
<div class="side"><div><span class="lab">7 days</span><div class="big num">{round(p7*100)}<small>%</small></div><span class="bl">stats {pct(b7)}</span></div>
<div><span class="lab">90 days</span><div class="big num">{round(p90*100)}<small>%</small></div><span class="bl">stats {pct(b90)}</span></div></div></div></div>
{oneline(d)}{more(d)}""", extra)


def g_ruler(dyad="IRN-ISR"):
    """G: big numbers above one shared ruler carrying all three marks."""
    d = D[dyad]
    extra = """.nums{display:flex;gap:clamp(20px,5vw,56px);margin-top:22px;flex-wrap:wrap}
.one{position:relative;height:64px;margin-top:22px}.one::before{content:"";position:absolute;left:0;right:0;top:30px;height:2px;background:var(--rule)}
.one .m{position:absolute;top:18px;width:4px;height:26px;margin-left:-2px;background:var(--sig);border-radius:2px}
.one .m span{position:absolute;top:-20px;left:50%;transform:translateX(-50%);font-size:12px;font-weight:650;white-space:nowrap;color:var(--sig)}
.one .bm{position:absolute;top:24px;width:10px;height:14px;margin-left:-5px;border:2px solid var(--base);border-radius:2px}
.one .t{position:absolute;top:48px;font-size:11px;color:var(--ink3);transform:translateX(-50%)}"""
    nums = "".join(f'<div><span class="lab">within {h} days</span><div class="big num">{round(p*100)}<small>%</small></div>'
                   f'<span class="bl num">statistics alone {pct(b)}</span></div>' for h, p, b in zip((7, 30, 90), d["p"], d["base"]))
    marks = "".join(f'<span class="bm" style="left:{b*100:.0f}%"></span>' for b in d["base"])
    marks += "".join(f'<span class="m" style="left:{p*100:.0f}%"><span>{h} d</span></span>' for h, p in zip((7, 30, 90), d["p"]))
    ticks = "".join(f'<span class="t" style="left:{t}%">{t}%</span>' for t in (0, 25, 50, 75, 100))
    return page("G · One ruler", head(dyad) + f'<div class="nums">{nums}</div><div class="one" aria-hidden="true">{marks}{ticks}</div>{KEY}{oneline(d)}{more(d)}', extra)


def board():
    items = [("E", "Three big numbers", "round2/e-row.html", "7 / 30 / 90 as equal large numbers, each with A's ruler and the no-AI value under it. One plain sentence, then collapsed sections."),
             ("F", "Dots hero", "round2/f-hero.html", "The 30-day number leads, with D's 100-dot picture; 7 and 90 days as large secondary numbers. Collapsed sections below."),
             ("G", "One ruler", "round2/g-ruler.html", "Three large numbers over one shared ruler carrying all three marks, so the climb from 7 to 90 days shows at a glance."),
             ("E", "Three big numbers · Iran–US (active)", "round2/e-row-usa.html", "E on the active dyad, to see how high numbers and the Active badge look.")]
    doc = lambda src: escape((OUT / src).read_text(encoding="utf-8"), quote=True)
    cards = "".join(f"""<section><h2>{k} · {n}</h2><p>{t}</p><div class="pair">
<figure><iframe srcdoc="{doc(src)}" title="{k} desktop" class="dk"></iframe><figcaption>Desktop</figcaption></figure>
<figure><iframe srcdoc="{doc(src)}" title="{k} phone" class="ph"></iframe><figcaption>Phone</figcaption></figure></div>
<p class="f">File: design/{src} (open it and click the sections to expand)</p></section>""" for k, n, src, t in items)
    css = """body{margin:0;font:15px/1.5 system-ui,sans-serif;background:#e9ecec;color:#142023}.w{max-width:1400px;margin:0 auto;padding:20px}
h1{font-size:22px;margin:0 0 4px}section{background:#fff;border-radius:8px;padding:16px;margin-top:18px}h2{margin:0;font-size:18px}
p{margin:4px 0 12px;color:#44555a}.pair{display:flex;gap:16px;align-items:flex-start;overflow-x:auto}figure{margin:0}
figcaption{font-size:12px;color:#5f6f73;margin-top:4px}iframe{border:1px solid #c9d2d1;border-radius:6px;background:#fff}
.dk{width:1280px;height:820px;transform:scale(.62);transform-origin:0 0;margin:0 -486px -311px 0}
.ph{width:375px;height:760px;transform:scale(.68);transform-origin:0 0;margin:0 -120px -243px 0}"""
    (OUT / "board2.html").write_text(
        f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Round 2: A + D</title><style>{css}</style></head>'
        f'<body><div class="w"><h1>Round 2: Scale + Plain brief (sample data)</h1><p>Big numbers up front; long text in collapsed sections.</p>{cards}</div></body></html>',
        encoding="utf-8")


if __name__ == "__main__":
    for name, html in (("e-row", e_row()), ("f-hero", f_hero()), ("g-ruler", g_ruler()), ("e-row-usa", e_row("IRN-USA"))):
        (OUT / "round2" / f"{name}.html").write_text(html, encoding="utf-8")
    board()
    print("design/board2.html")
