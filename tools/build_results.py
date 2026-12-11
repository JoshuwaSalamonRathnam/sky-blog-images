"""Client Results series thumbnails for skydesigners.lk (Dec 2026). Separate from the daily neon/clean/pop/caption styles.

Usage: python3 tools/build_results.py spec.json out_prefix
Writes <out_prefix>-r1.jpg, -r2.jpg, -r3.jpg (1200x675, rendered at 2x).

spec: {"client": "Home Items", "month": "Nov 2026", "roas": "24.07×", "big_label": "return on ad spend",
       "stats": [["Ad spend","LKR 422,211"],["Sofa sales","LKR 10.16M"],["Orders","56"]],
       "idea": ["LKR 422K in ads,", "LKR 10.16M"], "hi": "in sofas",
       "funnel": [["Enquiries",5106],["Orders",56]], "funnel_note": "1.1% of enquiries ordered", "bar_prefix": "",
       "poses": ["money-happy","magnifying-glass"]}
r1 Scoreboard: cream paper, giant ROAS, three stat tiles, no character.
r2 Ledger: deep green ledger lines, headline with lime box, receipt card, Josh (poses[0]).
r3 Funnel: charcoal, headline, bars drawn to true scale from real numbers, Josh (poses[1]).
Every number must come from the article's sources.
"""
import sys, json, html, pathlib, asyncio
from playwright.async_api import async_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
FONTS = (ROOT / "assets" / "fonts").as_uri()
CHAR = (ROOT / "assets" / "character").as_uri()
e = html.escape

BASE = f"""
@font-face{{font-family:P;src:url({FONTS}/poppins-latin-500-normal.woff2);font-weight:500}}
@font-face{{font-family:P;src:url({FONTS}/poppins-latin-600-normal.woff2);font-weight:600}}
@font-face{{font-family:P;src:url({FONTS}/poppins-latin-700-normal.woff2);font-weight:700}}
@font-face{{font-family:P;src:url({FONTS}/poppins-latin-800-normal.woff2);font-weight:800}}
@font-face{{font-family:P;src:url({FONTS}/poppins-latin-900-normal.woff2);font-weight:900}}
*{{margin:0;padding:0;box-sizing:border-box}}
body{{width:1200px;height:675px;overflow:hidden;position:relative;font-family:P,sans-serif}}
.badge{{position:absolute;display:flex;align-items:center;gap:10px;font-weight:700;font-size:17px;letter-spacing:.16em;text-transform:uppercase;padding:9px 16px;border-radius:6px}}
.badge i{{width:10px;height:10px;border-radius:50%;background:#2BD576;display:block}}
.dom{{position:absolute;font-weight:600;font-size:17px;letter-spacing:.04em}}
.hi{{background:#C8F55A;color:#0B2B21;padding:0 14px;border-radius:6px;box-decoration-break:clone;-webkit-box-decoration-break:clone}}
"""


def badge(month, dark):
    bg, fg = ("#0B2B21", "#F3EFE6") if dark else ("#C8F55A", "#0B2B21")
    return f'<div class="badge" style="left:56px;top:48px;background:{bg};color:{fg}"><i></i>Client results · {e(month)}</div>'


def r1(s):
    tiles = "".join(f'<div class="t"><span>{e(k)}</span><b>{e(v)}</b></div>' for k, v in s["stats"])
    n = len(s["roas"])
    size = 250 if n <= 5 else 215
    css = BASE + """
body{background:#F3EFE6;color:#111}
.rule{position:absolute;left:56px;right:56px;top:108px;border-top:3px solid #111}
.client{position:absolute;left:56px;top:128px;font-weight:800;font-size:46px;letter-spacing:-.01em;text-transform:uppercase}
.big{position:absolute;left:44px;top:170px;font-weight:900;letter-spacing:-.06em;line-height:1;color:#111}
.lab{position:absolute;left:60px;top:450px;font-weight:700;font-size:28px;color:#0E7A47;text-transform:uppercase;letter-spacing:.08em}
.tiles{position:absolute;right:56px;top:150px;width:400px;display:flex;flex-direction:column;gap:16px}
.t{border:3px solid #111;border-radius:10px;padding:16px 22px;background:#fff;display:flex;flex-direction:column}
.t span{font-weight:600;font-size:18px;color:#555;text-transform:uppercase;letter-spacing:.08em}
.t b{font-weight:800;font-size:40px;letter-spacing:-.02em}
.foot{position:absolute;left:56px;right:56px;bottom:40px;border-top:3px solid #111;padding-top:14px;display:flex;justify-content:space-between;font-weight:700;font-size:18px}
"""
    body = (f'{badge(s["month"], True)}<div class="rule"></div><div class="client">{e(s["client"])}</div>'
            f'<div class="big" style="font-size:{size}px">{e(s["roas"])}</div><div class="lab">{e(s["big_label"])}</div>'
            f'<div class="tiles">{tiles}</div><div class="foot"><span>Sky Designers</span><span>skydesigners.lk/blog</span></div>')
    return css, body


def headline(s, size):
    lines = "".join(f"<div>{e(l)}</div>" for l in s["idea"])
    return f'<div class="h" style="font-size:{size}px">{lines}<div><span class="hi">{e(s["hi"])}</span></div></div>'


def hsize(s):
    longest = max(len(x) for x in s["idea"] + [s["hi"]])
    return 72 if longest <= 13 else 62 if longest <= 17 else 54


def r2(s):
    k = s["stats"]
    css = BASE + """
body{background:#0B2B21;color:#fff}
.lines{position:absolute;inset:0;background-image:repeating-linear-gradient(0deg,rgba(200,245,90,.07) 0 1px,transparent 1px 44px)}
.glow{position:absolute;right:-80px;bottom:-140px;width:640px;height:640px;border-radius:50%;background:radial-gradient(circle,rgba(200,245,90,.28),transparent 65%)}
.client{position:absolute;left:56px;top:112px;font-weight:700;font-size:24px;color:#C8F55A;letter-spacing:.04em}
.h{position:absolute;left:56px;top:150px;width:700px;font-weight:900;line-height:1.12;letter-spacing:-.02em}
.card{position:absolute;left:56px;bottom:56px;width:680px;background:#F3EFE6;color:#111;border-radius:14px;padding:20px 26px;display:flex;align-items:center;gap:24px;box-shadow:0 18px 40px rgba(0,0,0,.35)}
.card .col{display:flex;flex-direction:column}
.card span{font-weight:600;font-size:15px;color:#555;text-transform:uppercase;letter-spacing:.08em}
.card b{font-weight:800;font-size:28px;white-space:nowrap;letter-spacing:-.02em}
.card .arr{font-size:30px;font-weight:800;color:#0E7A47}
.card .roas{margin-left:auto;background:#0E7A47;color:#fff;border-radius:10px;padding:8px 14px;text-align:center}
.card .roas b{font-size:34px;color:#fff}.card .roas span{color:#D9F7C5;font-size:12px}
.person{position:absolute;right:-10px;bottom:0;height:600px;-webkit-mask-image:linear-gradient(to right,transparent 0,#000 7%)}
.dom{left:640px;top:60px;color:#C8F55A}
"""
    body = (f'<div class="lines"></div><div class="glow"></div>{badge(s["month"], False)}<div class="dom">skydesigners.lk/blog</div>'
            f'<div class="client">{e(s["client"])}</div>{headline(s, hsize(s))}'
            f'<img class="person" src="{CHAR}/{e(s["poses"][0])}.png">'
            f'<div class="card"><div class="col"><span>{e(k[0][0])}</span><b>{e(k[0][1])}</b></div><div class="arr">→</div>'
            f'<div class="col"><span>{e(k[1][0])}</span><b>{e(k[1][1])}</b></div>'
            f'<div class="roas col"><b>{e(s["roas"])}</b><span>ROAS</span></div></div>')
    return css, body


def r3(s):
    mx = max(v for _, v in s["funnel"])
    pre = s.get("bar_prefix", "")
    bars = ""
    for i, (lab, v) in enumerate(s["funnel"]):
        w = max(8, round(560 * v / mx))
        col = "#C8F55A" if i == len(s["funnel"]) - 1 else "#5FD39A"
        bars += (f'<div class="bar"><div class="lab">{e(lab)}</div><div class="row"><i style="width:{w}px;background:{col}"></i>'
                 f'<b>{e(pre)}{v:,}</b></div></div>')
    css = BASE + """
body{background:#121715;color:#fff}
.grid{position:absolute;inset:0;background-image:linear-gradient(rgba(255,255,255,.04) 1px,transparent 1px),linear-gradient(90deg,rgba(255,255,255,.04) 1px,transparent 1px);background-size:56px 56px}
.client{position:absolute;left:56px;top:112px;font-weight:700;font-size:24px;color:#C8F55A;letter-spacing:.04em}
.h{position:absolute;left:56px;top:148px;width:720px;font-weight:900;line-height:1.1;letter-spacing:-.02em}
.bars{position:absolute;left:56px;bottom:74px;width:720px;display:flex;flex-direction:column;gap:12px}
.bar .lab{font-weight:600;font-size:17px;color:#B9C4BF;margin-bottom:4px}
.bar .row{display:flex;align-items:center;gap:14px}
.bar i{display:block;height:26px;border-radius:5px}
.bar b{font-weight:800;font-size:24px}
.note{position:absolute;left:56px;bottom:36px;font-weight:600;font-size:15px;color:#8C9A94}
.person{position:absolute;right:-20px;bottom:0;height:610px;-webkit-mask-image:linear-gradient(to right,transparent 0,#000 7%)}
.dom{left:640px;top:60px;color:#8C9A94}
"""
    body = (f'<div class="grid"></div>{badge(s["month"], False)}<div class="dom">skydesigners.lk/blog</div>'
            f'<div class="client">{e(s["client"])} · {e(s["roas"])} ROAS</div>{headline(s, min(hsize(s), 62))}'
            f'<img class="person" src="{CHAR}/{e(s["poses"][1])}.png">'
            f'<div class="bars">{bars}</div><div class="note">{e(s["funnel_note"])}</div>')
    return css, body


async def render(spec, prefix):
    async with async_playwright() as p:
        kw = {}
        import os
        if os.path.exists("/usr/bin/google-chrome") and not os.environ.get("GITHUB_ACTIONS"):
            kw["executable_path"] = "/usr/bin/google-chrome"
        b = await p.chromium.launch(**kw)
        pg = await b.new_page(viewport={"width": 1200, "height": 675}, device_scale_factor=2)
        for name, fn in (("r1", r1), ("r2", r2), ("r3", r3)):
            css, body = fn(spec)
            tmp = ROOT / "render" / f"_results_tmp_{name}.html"
            tmp.write_text(f"<!doctype html><html><head><meta charset='utf-8'><style>{css}</style></head><body>{body}</body></html>")
            await pg.goto(tmp.as_uri(), wait_until="load")
            await pg.evaluate("document.fonts.ready")
            await pg.wait_for_timeout(300)
            await pg.screenshot(path=f"{prefix}-{name}.jpg", type="jpeg", quality=88)
            tmp.unlink()
        await b.close()


if __name__ == "__main__":
    asyncio.run(render(json.load(open(sys.argv[1])), sys.argv[2]))
    print("ok", sys.argv[2])
