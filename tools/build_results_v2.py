"""Client Results thumbnails v2 (Dec 2026): six layouts with generous spacing.

Josh's feedback on v1 (11 Dec): some text and lines touched each other. v2 rules:
- normal letter-spacing on numbers (no negative tracking), so digits never touch
- headline lines and the highlight box are flex items with a fixed gap, never overlapping
- every block sits in a flex column with explicit gaps; nothing is absolutely stacked on text

Usage: python3 tools/build_results_v2.py spec.json out_prefix [layouts]
Writes <out_prefix>-v1.jpg ... -v6.jpg (1200x675 at 2x). Same spec keys as build_results.py.
v1 Scoreboard  v2 Ledger + Josh  v3 Funnel + Josh  v4 Split panel + Josh  v5 Spend -> Revenue  v6 Headline card + Josh

Josh, 11 Dec 2026: v1, v2, v4, v5, v6 are the approved structures; v3 (funnel) is dropped.
Send only 3 options per article, picked from the approved five. Default render = v1,v2,v6.
"""
import sys, json, html, pathlib, asyncio, os
from playwright.async_api import async_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
FONTS = (ROOT / "assets" / "fonts").as_uri()
CHAR = (ROOT / "assets" / "character").as_uri()
e = html.escape
LIME, GREEN, DEEP, CREAM, INK = "#C8F55A", "#0E7A47", "#0B2B21", "#F3EFE6", "#111"

BASE = f"""
@font-face{{font-family:P;src:url({FONTS}/poppins-latin-500-normal.woff2);font-weight:500}}
@font-face{{font-family:P;src:url({FONTS}/poppins-latin-600-normal.woff2);font-weight:600}}
@font-face{{font-family:P;src:url({FONTS}/poppins-latin-700-normal.woff2);font-weight:700}}
@font-face{{font-family:P;src:url({FONTS}/poppins-latin-800-normal.woff2);font-weight:800}}
@font-face{{font-family:P;src:url({FONTS}/poppins-latin-900-normal.woff2);font-weight:900}}
*{{margin:0;padding:0;box-sizing:border-box}}
body{{width:1200px;height:675px;overflow:hidden;position:relative;font-family:P,sans-serif}}
.top{{position:absolute;left:64px;right:64px;top:52px;display:flex;align-items:center;justify-content:space-between;z-index:3}}
.badge{{display:flex;align-items:center;gap:12px;font-weight:700;font-size:16px;letter-spacing:.14em;text-transform:uppercase;padding:10px 18px;border-radius:8px}}
.badge i{{width:10px;height:10px;border-radius:50%;background:#2BD576;display:block}}
.dom{{font-weight:600;font-size:17px;letter-spacing:.03em}}
.num{{letter-spacing:0;font-variant-numeric:tabular-nums}}
.hl{{display:flex;flex-direction:column;align-items:flex-start;gap:14px;font-weight:900;line-height:1.08;letter-spacing:-.005em}}
.hl .box{{background:{LIME};color:{DEEP};padding:6px 18px 10px;border-radius:10px}}
.person{{position:absolute;bottom:0;-webkit-mask-image:linear-gradient(to right,transparent 0,#000 8%)}}
"""


def top(month, dark_badge, dom_color, dom=True):
    bg, fg = (DEEP, CREAM) if dark_badge else (LIME, DEEP)
    d = f'<div class="dom" style="color:{dom_color}">skydesigners.lk/blog</div>' if dom else ""
    return f'<div class="top"><div class="badge" style="background:{bg};color:{fg}"><i></i>Client results · {e(month)}</div>{d}</div>'


def hl(s, size):
    lines = "".join(f"<div>{e(l)}</div>" for l in s["idea"])
    return f'<div class="hl" style="font-size:{size}px">{lines}<div class="box">{e(s["hi"])}</div></div>'


def hsize(s, big=66):
    longest = max(len(x) for x in s["idea"] + [s["hi"]])
    return big if longest <= 12 else big - 8 if longest <= 16 else big - 16 if longest <= 20 else big - 22


def v1(s):  # Scoreboard, no character
    tiles = "".join(f'<div class="t"><span>{e(k)}</span><b class="num">{e(v)}</b></div>' for k, v in s["stats"])
    css = BASE + f"""
body{{background:{CREAM};color:{INK}}}
.rule{{position:absolute;left:64px;right:64px;top:118px;border-top:3px solid {INK}}}
.left{{position:absolute;left:64px;top:146px;width:600px;display:flex;flex-direction:column;gap:18px}}
.client{{font-weight:800;font-size:40px;text-transform:uppercase;letter-spacing:.02em}}
.big{{font-weight:900;font-size:200px;line-height:.95;color:{INK}}}
.lab{{font-weight:700;font-size:24px;color:{GREEN};text-transform:uppercase;letter-spacing:.08em;line-height:1.3;max-width:520px}}
.tiles{{position:absolute;right:64px;top:146px;width:410px;display:flex;flex-direction:column;gap:18px}}
.t{{border:3px solid {INK};border-radius:12px;padding:16px 24px;background:#fff;display:flex;flex-direction:column;gap:6px}}
.t span{{font-weight:600;font-size:16px;color:#555;text-transform:uppercase;letter-spacing:.08em}}
.t b{{font-weight:800;font-size:36px;line-height:1.1}}
.foot{{position:absolute;left:64px;right:64px;bottom:40px;border-top:3px solid {INK};padding-top:14px;display:flex;justify-content:space-between;font-weight:700;font-size:17px}}
"""
    body = (top(s["month"], True, INK, dom=False) + '<div class="rule"></div>'
            f'<div class="left"><div class="client">{e(s["client"])}</div><div class="big num">{e(s["roas"])}</div>'
            f'<div class="lab">{e(s["big_label"])}</div></div><div class="tiles">{tiles}</div>'
            '<div class="foot"><span>Sky Designers</span><span>skydesigners.lk/blog</span></div>')
    return css, body


def v2(s):  # Ledger + Josh
    k = s["stats"]
    css = BASE + f"""
body{{background:{DEEP};color:#fff}}
.lines{{position:absolute;inset:0;background-image:repeating-linear-gradient(0deg,rgba(200,245,90,.06) 0 1px,transparent 1px 44px)}}
.glow{{position:absolute;right:-80px;bottom:-140px;width:640px;height:640px;border-radius:50%;background:radial-gradient(circle,rgba(200,245,90,.26),transparent 65%)}}
.main{{position:absolute;left:64px;top:132px;width:660px;display:flex;flex-direction:column;gap:22px}}
.client{{font-weight:700;font-size:22px;color:{LIME};letter-spacing:.06em;text-transform:uppercase}}
.card{{position:absolute;left:64px;bottom:52px;width:640px;background:{CREAM};color:{INK};border-radius:16px;padding:22px 28px;display:flex;align-items:center;gap:22px;box-shadow:0 18px 40px rgba(0,0,0,.35);z-index:2}}
.col{{display:flex;flex-direction:column;gap:6px}}
.card span{{font-weight:600;font-size:14px;color:#555;text-transform:uppercase;letter-spacing:.08em}}
.card b{{font-weight:800;font-size:26px;white-space:nowrap;line-height:1.1}}
.arr{{font-size:26px;font-weight:800;color:{GREEN}}}
.roas{{margin-left:auto;background:{GREEN};border-radius:12px;padding:10px 16px;align-items:center}}
.roas b{{font-size:30px;color:#fff}}.roas span{{color:#D9F7C5;font-size:12px}}
.person{{right:-10px;height:590px}}
"""
    body = ('<div class="lines"></div><div class="glow"></div>' + top(s["month"], False, LIME) +
            f'<div class="main"><div class="client">{e(s["client"])}</div>{hl(s, hsize(s))}</div>'
            f'<img class="person" src="{CHAR}/{e(s["poses"][0])}.png">'
            f'<div class="card"><div class="col"><span>{e(k[0][0])}</span><b class="num">{e(k[0][1])}</b></div><div class="arr">→</div>'
            f'<div class="col"><span>{e(k[1][0])}</span><b class="num">{e(k[1][1])}</b></div>'
            f'<div class="col roas"><b class="num">{e(s["roas"])}</b><span>ROAS</span></div></div>')
    return css, body


def v3(s):  # Funnel + Josh
    mx = max(v for _, v in s["funnel"])
    pre = s.get("bar_prefix", "")
    bars = ""
    for i, (lab, v) in enumerate(s["funnel"]):
        w = max(10, round(500 * v / mx))
        col = LIME if i == len(s["funnel"]) - 1 else "#5FD39A"
        bars += (f'<div class="bar"><div class="lab">{e(lab)}</div><div class="row"><i style="width:{w}px;background:{col}"></i>'
                 f'<b class="num">{e(pre)}{v:,}</b></div></div>')
    css = BASE + f"""
body{{background:#121715;color:#fff}}
.grid{{position:absolute;inset:0;background-image:linear-gradient(rgba(255,255,255,.035) 1px,transparent 1px),linear-gradient(90deg,rgba(255,255,255,.035) 1px,transparent 1px);background-size:56px 56px}}
.main{{position:absolute;left:64px;top:128px;width:700px;display:flex;flex-direction:column;gap:18px}}
.client{{font-weight:700;font-size:22px;color:{LIME};letter-spacing:.04em}}
.bars{{width:640px;display:flex;flex-direction:column;gap:12px;margin-top:10px}}
.bar .lab{{font-weight:600;font-size:15px;color:#B9C4BF;margin-bottom:6px}}
.bar .row{{display:flex;align-items:center;gap:16px}}
.bar i{{display:block;height:20px;border-radius:5px}}
.bar b{{font-weight:800;font-size:22px}}
.note{{position:absolute;left:64px;bottom:36px;font-weight:600;font-size:15px;color:#8C9A94}}
.person{{right:-20px;height:600px}}
"""
    body = ('<div class="grid"></div>' + top(s["month"], False, "#8C9A94") +
            f'<div class="main"><div class="client">{e(s["client"])}  ·  <span class="num">{e(s["roas"])}</span> ROAS</div>{hl(s, min(hsize(s), 52 if len(s["funnel"]) < 3 else 44))}<div class="bars">{bars}</div></div>'
            f'<img class="person" src="{CHAR}/{e(s["poses"][1])}.png">'
            f'<div class="note">{e(s["funnel_note"])}</div>')
    return css, body


def v4(s):  # Split panel + Josh
    rows = "".join(f'<div class="r"><span>{e(k)}</span><b class="num">{e(v)}</b></div>' for k, v in s["stats"])
    css = BASE + f"""
body{{background:#E7F2EC;color:{INK}}}
.panel{{position:absolute;left:0;top:0;bottom:0;width:640px;background:{DEEP};color:#fff}}
.main{{position:absolute;left:64px;top:136px;width:520px;display:flex;flex-direction:column;gap:14px}}
.client{{font-weight:800;font-size:34px;letter-spacing:.01em;color:#fff}}
.big{{font-weight:900;font-size:150px;line-height:1;color:{LIME}}}
.lab{{font-weight:700;font-size:20px;letter-spacing:.08em;text-transform:uppercase;color:#D9F7C5;line-height:1.3}}
.rows{{position:absolute;left:64px;bottom:52px;width:512px;display:flex;flex-direction:column;gap:0;border-top:1px solid rgba(255,255,255,.22)}}
.r{{display:flex;justify-content:space-between;align-items:baseline;padding:12px 0;border-bottom:1px solid rgba(255,255,255,.22);color:#fff}}
.r span{{font-weight:600;font-size:16px;color:#B9D3C6;text-transform:uppercase;letter-spacing:.06em}}
.r b{{font-weight:800;font-size:24px}}
.person{{right:0;height:560px;-webkit-mask-image:none}}
.top .dom{{color:{DEEP}}}
"""
    body = ('<div class="panel"></div>' + top(s["month"], False, DEEP) +
            f'<div class="main"><div class="client">{e(s["client"])}</div><div class="big num">{e(s["roas"])}</div>'
            f'<div class="lab">{e(s["big_label"])}</div></div><div class="rows">{rows}</div>'
            f'<img class="person" src="{CHAR}/{e(s["poses"][0])}.png">')
    return css, body


def v5(s):  # Spend -> Revenue, no character
    k = s["stats"]
    css = BASE + f"""
body{{background:#101412;color:#fff}}
.client{{position:absolute;left:64px;top:140px;font-weight:800;font-size:40px;letter-spacing:.01em}}
.row{{position:absolute;left:64px;right:64px;top:240px;display:flex;align-items:stretch;gap:28px}}
.blk{{flex:1;border-radius:18px;padding:28px 32px;display:flex;flex-direction:column;gap:12px}}
.blk span{{font-weight:600;font-size:17px;text-transform:uppercase;letter-spacing:.1em}}
.blk b{{font-weight:900;font-size:58px;line-height:1.05}}
.a{{background:#1E2622}}.a span{{color:#9FB0A8}}
.b{{background:{LIME};color:{DEEP}}}.b span{{color:{GREEN}}}
.arr{{align-self:center;font-weight:900;font-size:56px;color:{LIME}}}
.bottom{{position:absolute;left:64px;right:64px;bottom:52px;display:flex;align-items:center;justify-content:space-between;gap:24px}}
.chip{{display:flex;align-items:baseline;gap:14px;background:{GREEN};border-radius:14px;padding:12px 22px}}
.chip b{{font-weight:900;font-size:40px}}.chip span{{font-weight:700;font-size:18px;color:#D9F7C5;letter-spacing:.06em;text-transform:uppercase}}
.third{{font-weight:700;font-size:22px;color:#C9D4CF}}.third b{{color:#fff;font-weight:800;font-size:28px;margin-left:10px}}
"""
    third = f'<div class="third">{e(k[2][0])}<b class="num">{e(k[2][1])}</b></div>' if len(k) > 2 else ""
    body = (top(s["month"], False, "#8C9A94") + f'<div class="client">{e(s["client"])}</div>'
            f'<div class="row"><div class="blk a"><span>{e(k[0][0])}</span><b class="num">{e(k[0][1])}</b></div>'
            f'<div class="arr">→</div><div class="blk b"><span>{e(k[1][0])}</span><b class="num">{e(k[1][1])}</b></div></div>'
            f'<div class="bottom"><div class="chip"><b class="num">{e(s["roas"])}</b><span>{e(s["big_label"])}</span></div>{third}</div>')
    return css, body


def v6(s):  # Headline card + Josh
    k = s["stats"]
    strip = "".join(f'<div class="c"><span>{e(a)}</span><b class="num">{e(b)}</b></div>' for a, b in k)
    css = BASE + f"""
body{{background:{CREAM};color:{INK}}}
.dots{{position:absolute;inset:0;background-image:radial-gradient(rgba(14,122,71,.14) 1.5px,transparent 1.5px);background-size:28px 28px}}
.main{{position:absolute;left:64px;top:136px;width:700px;display:flex;flex-direction:column;gap:20px}}
.client{{font-weight:700;font-size:22px;color:{GREEN};letter-spacing:.06em;text-transform:uppercase}}
.hl{{color:{INK}}}
.strip{{position:absolute;left:64px;bottom:52px;width:700px;display:flex;gap:16px;z-index:2}}
.c{{flex:1;background:#fff;border:2px solid {INK};border-radius:12px;padding:12px 16px;display:flex;flex-direction:column;gap:4px}}
.c span{{font-weight:600;font-size:13px;color:#555;text-transform:uppercase;letter-spacing:.07em;white-space:nowrap}}
.c b{{font-weight:800;font-size:22px;white-space:nowrap}}
.person{{right:-10px;height:580px}}
.ring{{position:absolute;right:40px;bottom:-120px;width:520px;height:520px;border-radius:50%;background:{LIME}}}
"""
    body = ('<div class="dots"></div><div class="ring"></div>' + top(s["month"], True, INK) +
            f'<div class="main"><div class="client">{e(s["client"])}  ·  <span class="num">{e(s["roas"])}</span> ROAS</div>{hl(s, hsize(s, 62))}</div>'
            f'<img class="person" src="{CHAR}/{e(s["poses"][2] if len(s["poses"]) > 2 else s["poses"][0])}.png">'
            f'<div class="strip">{strip}</div>')
    return css, body


LAYOUTS = {"v1": v1, "v2": v2, "v3": v3, "v4": v4, "v5": v5, "v6": v6}


async def render(spec, prefix, names):
    async with async_playwright() as p:
        kw = {}
        if os.path.exists("/usr/bin/google-chrome") and not os.environ.get("GITHUB_ACTIONS"):
            kw["executable_path"] = "/usr/bin/google-chrome"
        b = await p.chromium.launch(**kw)
        pg = await b.new_page(viewport={"width": 1200, "height": 675}, device_scale_factor=2)
        for name in names:
            css, body = LAYOUTS[name](spec)
            tmp = ROOT / "render" / f"_results2_tmp_{name}.html"
            tmp.write_text(f"<!doctype html><html><head><meta charset='utf-8'><style>{css}</style></head><body>{body}</body></html>")
            await pg.goto(tmp.as_uri(), wait_until="load")
            await pg.evaluate("document.fonts.ready")
            await pg.wait_for_timeout(300)
            await pg.screenshot(path=f"{prefix}-{name}.jpg", type="jpeg", quality=88)
            tmp.unlink()
        await b.close()


if __name__ == "__main__":
    names = sys.argv[3].split(",") if len(sys.argv) > 3 else ["v1", "v2", "v6"]
    asyncio.run(render(json.load(open(sys.argv[1])), sys.argv[2], names))
    print("ok", sys.argv[2])
