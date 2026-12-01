#!/usr/bin/env python3
"""Build a figure/table catalog from a textbook PDF.
usage: figcat.py <pdf> <slug> <caption-regex> [first_page last_page]
Writes <outdir>/<slug>/catalog_<p0>_<p1>.json and PNG crops (rendered at 2.5x).
The PDF is yours to supply. Crops are for your own study notes; do not redistribute them.
Environment: FIGCAT_OUT (default ./figs), FIGCAT_IGNORE (regex for watermark text to ignore),
ATLAS=1 (figure atlases whose labels sit outside the picture).
"""
import sys, re, os, json
import pymupdf as fitz

pdf, slug, pat = sys.argv[1], sys.argv[2], sys.argv[3]
doc = fitz.open(pdf)
p0 = int(sys.argv[4]) if len(sys.argv) > 4 else 0
p1 = int(sys.argv[5]) if len(sys.argv) > 5 else len(doc)
out = os.path.join(os.environ.get("FIGCAT_OUT", "figs"), slug)
IGNORE = re.compile(os.environ.get("FIGCAT_IGNORE") or r"(?!x)x")
os.makedirs(out, exist_ok=True)
CAP = re.compile(pat)
ZOOM = 2.5
import collections
_sz = collections.Counter()
for _pn in range(p0 + (p1 - p0) // 3, min(p0 + (p1 - p0) // 3 + 25, len(doc))):
    for _b in doc[_pn].get_text("dict")["blocks"]:
        if _b["type"] == 0:
            for _l in _b["lines"]:
                for _s in _l["spans"]:
                    _sz[round(_s["size"], 1)] += len(_s["text"])
BODY = _sz.most_common(1)[0][0] if _sz else 10
print("body font size", BODY)


def overlap_x(a0, a1, b0, b1):
    return max(0, min(a1, b1) - max(a0, b0))


cat = []
_dcache = {}
for pn in range(p0, min(p1, len(doc))):
    page = doc[pn]
    W, H = page.rect.width, page.rect.height
    blocks = [b for b in page.get_text("blocks") if b[6] == 0 and b[4].strip()]
    caps = [b for b in blocks if CAP.match(b[4].strip())]
    if not caps:
        continue
    imgs = [fitz.Rect(i["bbox"]) for i in page.get_image_info()]
    imgs = [r for r in imgs if r.width > 25 and r.height > 25 and r.width * r.height < 0.97 * W * H]
    try:
        dr = []
        for g in page.get_drawings():
            r = fitz.Rect(g["rect"])
            if r.width * r.height > 0.9 * W * H:
                continue
            if r.width < 2 and r.height < 2:
                continue
            dr.append(r)
    except Exception:
        dr = []
    graphics = imgs + dr
    capset = set(id(c) for c in caps)
    for c in caps:
        cr = fitz.Rect(c[:4])
        text = " ".join(c[4].split())
        kind = "table" if text.upper().startswith("TAB") else "figure"
        # column
        if cr.width > 0.6 * W:
            x0, x1 = 0, W
        elif (cr.x0 + cr.x1) / 2 < W / 2:
            x0, x1 = 0, W / 2 + 6
        else:
            x0, x1 = W / 2 - 6, W
        # widen column if a graphic directly above spans wider
        def incol(r):
            return overlap_x(r.x0, r.x1, x0, x1) > 0.6 * r.width

        def body(b):
            # body text block: long text, not a caption
            return len(b[4].strip()) > 220 and id(b) not in capset

        region = None
        # image containing caption (table rendered as image)
        cpt = fitz.Point((cr.x0 + cr.x1) / 2, (cr.y0 + cr.y1) / 2)
        if kind == "table":
            # style 1: filled box containing the caption
            boxes = [r for r in dr if r.contains(cpt) and r.height > cr.height + 25 and r.width > 100]
            if boxes:
                region = fitz.Rect(max(boxes, key=lambda r: r.width * r.height))
            else:
                # style 2: banner image holding the caption, rows in a smaller font below
                ban = [r for r in imgs if r.contains(cpt)]
                if ban:
                    b0 = ban[0]
                    lines = []
                    for tb in page.get_text("dict")["blocks"]:
                        if tb["type"] != 0:
                            continue
                        for l in tb["lines"]:
                            if not l["spans"] or not "".join(sp["text"] for sp in l["spans"]).strip():
                                continue
                            lr = fitz.Rect(l["bbox"])
                            if lr.y0 >= b0.y1 - 3 and lr.x0 >= b0.x0 - 4 and lr.x1 <= b0.x1 + 8:
                                lines.append((lr, max(sp["size"] for sp in l["spans"])))
                    lines.sort(key=lambda t: (t[0].y0, t[0].x0))
                    region = fitz.Rect(b0)
                    last = b0.y1
                    for lr, sz in lines:
                        if sz >= BODY - 0.45 or lr.y0 - last > 45:
                            if lr.y0 > last + 1:
                                break
                            continue
                        region |= lr
                        last = max(last, lr.y1)
        if region is None and kind == "figure":
          for r in imgs:
            if r.contains(cpt) and r.height > cr.height + 10:
                region = fitz.Rect(r)
                break
        if region is None and kind == "figure":
            # band method: everything between the nearest body text / caption / header above and this caption
            if id(page) not in _dcache:
                _dcache.clear()
                dl = []
                for tb in page.get_text("dict")["blocks"]:
                    if tb["type"] != 0: continue
                    szc = collections.Counter(); txt = ""
                    for l in tb["lines"]:
                        for sp in l["spans"]:
                            szc[round(sp["size"], 1)] += len(sp["text"].strip()); txt += sp["text"]
                    if not txt.strip(): continue
                    dl.append((fitz.Rect(tb["bbox"]), txt, szc.most_common(1)[0][0]))
                _dcache[id(page)] = dl
            dl = _dcache[id(page)]
            def is_body(t):
                r, txt, sz = t
                if IGNORE.search(txt): return False
                n_ = len(txt.strip())
                return (sz >= BODY - 0.45 and n_ > 100) or (sz >= BODY + 1.5 and n_ > 3) or r.y1 < 56 or CAP.match(txt.strip()) is not None
            top = 0
            for t in dl:
                r = t[0]
                if is_body(t) and r.y1 <= cr.y0 + 2 and overlap_x(r.x0, r.x1, x0, x1) > 0.5 * r.width and abs(r.y0 - cr.y0) > 1:
                    top = max(top, r.y1)
            # short caption under a full-width figure: widen when the other column has no body text in the band
            if not (x0 == 0 and x1 == W):
                othercap = any(id(c2) != id(c) and overlap_x(c2[0], c2[2], x0, x1) < 0.3 * (c2[2] - c2[0]) and c2[1] > top for c2 in caps)
                if not othercap and not any(is_body(t) and t[0].y1 < 700 and t[0].y0 < cr.y0 - 2 and t[0].y1 > top + 5 and t[0].y1 >= 56 for t in dl if t[0] != cr):
                    x0, x1 = 0, W
                    top = 0
                    for t in dl:
                        r = t[0]
                        if is_body(t) and r.y1 <= cr.y0 + 2 and abs(r.y0 - cr.y0) > 1: top = max(top, r.y1)
            top = max(top, 50)  # never include the running header rule
            items = [r for r in graphics if incol(r) and r.y1 <= cr.y0 + 6 and r.y0 >= top - 3]
            # drop tiles that belong to a figure continuing below this caption (tiled images of the next figure)
            below = [r for r in imgs if r.y1 > cr.y0 + 6]
            for _ in range(4):
                cont = [r for r in items if any(abs(r.y1 - q.y0) < 1.5 and overlap_x(r.x0, r.x1, q.x0, q.x1) > 2 for q in below)]
                if not cont: break
                items = [r for r in items if r not in cont]; below += cont
            if items:
                items += [t[0] for t in dl if not is_body(t) and not IGNORE.search(t[1]) and incol(t[0]) and t[0].y1 <= cr.y0 + 2 and t[0].y0 >= top - 1]
                region = fitz.Rect(min(r.x0 for r in items), min(r.y0 for r in items), max(r.x1 for r in items), max(r.y1 for r in items))
                region.y1 = min(region.y1, cr.y0 - 0.5)  # never clip into the caption
        if region is None:
            for direction in (("up", "down") if kind == "figure" else ("down", "up")):
                if direction == "up":
                    lim = 0
                    for b in blocks:
                        br = fitz.Rect(b[:4])
                        if br.y1 <= cr.y0 + 2 and overlap_x(br.x0, br.x1, x0, x1) > 0.5 * br.width and (body(b) or id(b) in capset) and b is not c:
                            # body text above: but only if no graphic sits between? take as limit
                            lim = max(lim, br.y1)
                    gs = [r for r in graphics if incol(r) and r.y1 <= cr.y0 + 6 and r.y0 >= lim - 6]
                    if gs:
                        region = fitz.Rect(min(r.x0 for r in gs), min(r.y0 for r in gs), max(r.x1 for r in gs), max(r.y1 for r in gs))
                        # full-width figure with narrow caption
                        break
                else:
                    lim = H
                    for b in blocks:
                        br = fitz.Rect(b[:4])
                        if br.y0 >= cr.y1 - 2 and overlap_x(br.x0, br.x1, x0, x1) > 0.5 * br.width and id(b) in capset and b is not c:
                            lim = min(lim, br.y0)
                    gs = [r for r in graphics if incol(r) and r.y0 >= cr.y0 - 6 and r.y1 <= lim + 6]
                    if gs:
                        region = fitz.Rect(min(r.x0 for r in gs), min(cr.y0, min(r.y0 for r in gs)), max(r.x1 for r in gs), max(r.y1 for r in gs))
                        region.x0 = min(region.x0, cr.x0)
                        region.x1 = max(region.x1, cr.x1)
                        break
        if region is None:
            continue
        # include small label text blocks overlapping the region edges
        for b in blocks:
            br = fitz.Rect(b[:4])
            if id(b) in capset or len(b[4].strip()) > 220:
                continue
            if br.intersects(region) and br.width * br.height < 0.25 * region.width * region.height:
                region |= br
        if os.environ.get("ATLAS"):
            for b in blocks:
                br = fitz.Rect(b[:4])
                if id(b) in capset or len(b[4].strip()) > 120:
                    continue
                if br.y0 >= region.y0 - 12 and br.y1 <= region.y1 + 12 and br.y1 < cr.y0 + 2:
                    region |= br
        region = (region + (-4, -4, 4, 4)) & page.rect
        for b in blocks:
            br = fitz.Rect(b[:4])
            if br.y0 < region.y1 - 1 < br.y1 - 1 and br.y0 > region.y0 + 20 and overlap_x(br.x0, br.x1, region.x0, region.x1) > 0.3 * br.width:
                region.y1 = br.y0 - 1  # stop above a text line the crop would slice through
        if kind == "figure" and cr.y0 > region.y0 + 20 and region.y1 > cr.y0 - 1 and region.y0 < cr.y0:
            region.y1 = cr.y0 - 1  # caption sits below: stop above it
        if region.width < 60 or region.height < 40:
            continue
        m = re.match(r"(?i)(fig(?:ure|\.)?|table)\s*([A-Z]?\d+[\-–\.]\d+[A-Z]?)", text)
        num = m.group(2).replace("–", "-") if m else f"p{pn+1}"
        fn = f"{slug}_{'tab' if kind=='table' else 'fig'}{num.replace('.', '-')}_p{pn+1}.png"
        k_ = 1
        while os.path.exists(os.path.join(out, fn)) and any(e["file"] == fn for e in cat):
            k_ += 1
            fn = f"{slug}_{'tab' if kind=='table' else 'fig'}{num.replace('.', '-')}_p{pn+1}_{k_}.png"
        pix = page.get_pixmap(matrix=fitz.Matrix(ZOOM, ZOOM), clip=region, alpha=False)
        pix.save(os.path.join(out, fn))
        cat.append({"book": slug, "page": pn + 1, "kind": kind, "num": num, "caption": text[:600], "file": fn,
                    "w": pix.width, "h": pix.height})
json.dump(cat, open(os.path.join(out, f"catalog_{p0}_{p1}.json"), "w"), ensure_ascii=False, indent=0)
print(slug, "captions->crops:", len(cat))
