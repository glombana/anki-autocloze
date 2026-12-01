#!/usr/bin/env python3
"""render_table.py spec.json out_dir

spec.json: [{"file": "name_without_extension", "title": "...", "cols": [...], "rows": [[...], ...],
             "source": "optional footer", "noteIds": [...]}]   (**bold** allowed in cells)
Renders each table to out_dir/media/<file>_h<H>.webp, H an exact multiple of 50 px, about 1100 px
wide, and writes out_dir/accept.json for build_updates.py. Needs Playwright with Chromium
(Python: pip install playwright && playwright install chromium; or the Node package).
"""
import sys, os, re, json, html, subprocess
from PIL import Image

CSS = ("body{margin:0;background:#fff;font:15px/1.35 Helvetica,Arial,sans-serif;color:#111}#t{width:1100px;padding:6px}"
       "h3{margin:0;padding:7px 10px;background:#1f4e79;color:#fff;font-size:17px}table{border-collapse:collapse;width:100%}"
       "th{background:#d9e6f2;text-align:left}th,td{border:1px solid #9ab;padding:6px 9px;vertical-align:top}"
       "tr:nth-child(even) td{background:#f5f8fb}.src{font-size:11px;color:#555;padding:3px 2px}")


def cell(t):
    t = html.escape(str(t).replace("–", "-").replace("—", "-"))
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)


def shoot(pages):
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            b = p.chromium.launch()
            pg = b.new_page(viewport={"width": 1120, "height": 800}, device_scale_factor=2)
            for h, o in pages:
                pg.goto("file://" + h); pg.query_selector("#t").screenshot(path=o)
            b.close()
    except ImportError:
        js = ("const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();"
              "const pg=await b.newPage({viewport:{width:1120,height:800},deviceScaleFactor:2});"
              "for(const [h,o] of " + json.dumps(pages) + "){await pg.goto('file://'+h);"
              "await (await pg.$('#t')).screenshot({path:o});}await b.close()})()")
        root = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()
        subprocess.run(["node", "-e", js], check=True, env={**os.environ, "NODE_PATH": root})


spec = json.load(open(sys.argv[1]))
out = os.path.abspath(sys.argv[2])
os.makedirs(out + "/media", exist_ok=True)
pages = []
for s in spec:
    src = f"<div class='src'>Source: {cell(s['source'])}</div>" if s.get("source") else ""
    h = (f"<html><head><meta charset='utf-8'><style>{CSS}</style></head><body><div id='t'><h3>{cell(s['title'])}</h3><table><tr>"
         + "".join(f"<th>{cell(c)}</th>" for c in s["cols"]) + "</tr>"
         + "".join("<tr>" + "".join(f"<td>{cell(c)}</td>" for c in r) + "</tr>" for r in s["rows"])
         + f"</table>{src}</div></body></html>")
    p = f"{out}/{s['file']}.html"
    open(p, "w").write(h)
    pages.append((p, f"{out}/{s['file']}.png"))
shoot(pages)
accept = {}
for s, (h, o) in zip(spec, pages):
    im = Image.open(o).convert("RGB")
    css_h = im.height / 2
    H = max(100, round(css_h / 50) * 50)
    im = im.resize((round(im.width * H / im.height), H), Image.LANCZOS)
    name = f"{s['file']}_h{H}.webp"
    im.save(f"{out}/media/{name}", "WEBP", quality=92, method=6)
    os.remove(o); os.remove(h)
    for nid in s.get("noteIds", []):
        accept[str(nid)] = {"figs": [f"{out}/media/{name}"]}
    print(name, im.size)
json.dump(accept, open(out + "/accept.json", "w"))
