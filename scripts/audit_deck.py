#!/usr/bin/env python3
"""audit_deck.py dump.json out_dir [--media <path to collection.media>] [--fix]

Formatting proof of a whole deck. Always writes out_dir/report.txt. With --fix it also writes
out_dir/updates.json (and out_dir/media/ for resized images) for push_fields.py. Nothing is
written to Anki by this script.

Mechanical fixes (--fix):
  Extra  opens with <br>; <br> before every image; width attributes removed; duplicate images
         removed; text lines moved above images; plain prose made italic; en and em dashes
         become hyphens; with --media, images whose height is not a multiple of 50 px are
         scaled DOWN to the next multiple and renamed (never upscaled, never overwritten)
  Text   en and em dashes become hyphens; a bare '<' before a digit is escaped; an article
         (the, a, an) at the edge of a bold run is moved outside the bold
Report only (need judgment): several images stacked in one Extra, images under 350 px or over
  800 px tall, soft (upscaled or low-resolution) images, clozes whose answer is not bold, articles bolded mid-run, question-style cards.
"""
import sys, os, re, json, html, collections
from ankiconnect import text_field, extra_field, plain

ART = r"(?:the|The|a|an|An)"


def unbold_articles(t):
    t = re.sub(rf"<b>({ART}) (?=[^<])", r"\1 <b>", t)          # <b>the X</b> -> the <b>X</b>
    t = re.sub(rf"(?<=[^>]) ({ART})</b>", r"</b> \1", t)       # <b>X the</b> -> <b>X</b> the
    t = re.sub(rf"<b>({ART})</b>", r"\1", t)                   # <b>the</b>   -> the
    return t


def fix_text(t):
    tags = set()
    n = t.replace("–", "-").replace("—", "-")
    if n != t: tags.add("dash")
    t = n
    n = re.sub(r"<(?=\d)", "&lt;", t)
    if n != t: tags.add("escape")
    t = n
    n = unbold_articles(t)
    if n != t: tags.add("article")
    return n, tags


def fix_extra(e, renamed):
    tags = set()
    if not e.strip():
        return e, tags
    def step(new, tag):
        nonlocal e
        if new != e: tags.add(tag); e = new
    step(e.replace("–", "-").replace("—", "-"), "dash")
    step(re.sub(r"<(?=\d)", "&lt;", e), "escape")
    step(re.sub(r"(<img[^>]*?)\s+(?:width|height)=\"?\d+\"?", r"\1", e), "width")
    seen = set()
    def dd(m):
        if m.group(2) in seen: return ""
        seen.add(m.group(2)); return m.group(0)
    step(re.sub(r'(<br\s*/?>)?<img[^>]*src="([^"]+)"[^>]*>', dd, e), "dup")
    step(re.sub(r'src="([^"]+)"', lambda m: 'src="%s"' % renamed.get(m.group(1), m.group(1)), e), "height")
    segs = re.split(r"<br\s*/?>", e)
    simple = all(("<img" not in s) or re.fullmatch(r"\s*<img[^>]*>\s*", s) for s in segs) \
        and all(s.count("<i>") == s.count("</i>") and s.count("<b>") == s.count("</b>") for s in segs) \
        and "<div" not in e
    if simple:
        tx = [s for s in segs if "<img" not in s and s.strip()]
        im = [s.strip() for s in segs if "<img" in s]
        ital = [s if re.search(r"<(i|b)>", s) else f"<i>{s.strip()}</i>" for s in tx]
        if ital != tx: tags.add("italic")
        new = "<br>" + "<br>".join(ital + im)
        first = e.find("<img")
        if first >= 0 and html.unescape(re.sub(r"<[^>]+>", "", e[first:])).strip(): tags.add("order")
        if new != e and not (tags & {"italic", "order"}): tags.add("br")
        e = new
    else:
        step(re.sub(r"(?<!<br>)(<img)", r"<br>\1", e), "br")
        if not e.startswith("<br>"): e = "<br>" + e; tags.add("br")
    return e, tags


def main():
    a = sys.argv[1:]
    dump, out = a[0], a[1]
    media = a[a.index("--media") + 1] if "--media" in a else None
    os.makedirs(out, exist_ok=True)
    notes = json.load(open(dump))
    T, E = text_field(), extra_field()
    rep = collections.defaultdict(list)
    renamed, sizes = {}, {}
    if media:
        from PIL import Image, ImageChops, ImageStat
        os.makedirs(os.path.join(out, "media"), exist_ok=True)
        files = sorted({f for n in notes for f in re.findall(r'<img[^>]*src="([^"]+)"', n["fields"].get(E, ""))})
        for f in files:
            p = os.path.join(media, f)
            if not os.path.exists(p):
                rep["image file missing from the media folder"].append(f); continue
            try:
                im = Image.open(p); w, h = im.size
            except Exception:
                rep["image unreadable"].append(f); continue
            sizes[f] = (w, h)
            g = im.convert("L")
            lo = g.resize((max(1, w // 2), max(1, h // 2)), Image.BOX).resize((w, h), Image.BICUBIC)
            soft = ImageStat.Stat(ImageChops.difference(g, lo)).mean[0]
            if soft < 1.0 and w * h > 40000: rep["image looks soft, likely upscaled or low resolution (re-crop from the source; heuristic)"].append(f"{f} {w}x{h} detail {soft:.2f}")
            if h < 350: rep["image under 350 px tall (left as is; upscaling blurs)"].append(f"{f} {w}x{h}")
            if h > 800: rep["image over 800 px tall"].append(f"{f} {w}x{h}")
            if h % 50 and h > 50 and "--fix" in a:
                t = h // 50 * 50
                name = re.sub(r"_h\d+(_v\d+)?$", "", os.path.splitext(f)[0]) + f"_h{t}.webp"
                k = 2
                while os.path.exists(os.path.join(media, name)) or name in renamed.values():
                    name = re.sub(r"(_v\d+)?\.webp$", f"_v{k}.webp", name); k += 1
                im.convert("RGB").resize((round(w * t / h), t), Image.LANCZOS).save(os.path.join(out, "media", name), "WEBP", quality=92, method=6)
                renamed[f] = name
            elif h % 50:
                rep["image height not a multiple of 50 px"].append(f"{f} {w}x{h}")
    ups, cnt = [], collections.Counter()
    for n in notes:
        t, e, nid = n["fields"].get(T, ""), n["fields"].get(E, ""), n["noteId"]
        nt, tt = fix_text(t)
        ne, te = fix_extra(e, renamed)
        for tag in tt: cnt["Text: " + tag] += 1
        for tag in te: cnt["Extra: " + tag] += 1
        if nt != t: ups.append({"noteId": nid, "field": T, "old": t, "new": nt})
        if ne != e: ups.append({"noteId": nid, "field": E, "old": e, "new": ne})
        p = plain(t)
        if len(re.findall(r"<img", ne)) > 1: rep["several images in one Extra (merge into one file)"].append(f"{nid} {p[:80]}")
        if p.endswith("?"): rep["card phrased as a question"].append(f"{nid} {p[:80]}")
        if re.match(r"(A|An|A\(n\)) ", p): rep["card opens with an article"].append(f"{nid} {p[:80]}")
        for b in re.findall(r"<b>(.*?)</b>", nt, re.S):
            if re.search(rf"(?<![\w\-(]){ART}(?![\w\-(])", re.sub(r"<[^>]+>", "", b)):
                rep["article still bold inside a bold run"].append(f"{nid} {p[:80]}"); break
        body = re.search(r"<br>\s*<br>", t)
        for m in re.finditer(r"\{\{c\d+::(.*?)(?:::[^}]*)?\}\}", t[:body.start()] if body else t, re.S):
            if "<b>" not in m.group(1) and not re.fullmatch(r"[\d.,\s]+", m.group(1)):
                rep["cloze answer not bold (stem)"].append(f"{nid} {p[:80]}"); break
    with open(os.path.join(out, "report.txt"), "w") as f:
        f.write(f"{len(notes)} notes audited\n\nMechanical fixes {'written to updates.json' if '--fix' in a else 'available with --fix'}:\n")
        for k, v in sorted(cnt.items()): f.write(f"  {k}: {v}\n")
        if renamed: f.write(f"  images resized to a multiple of 50 px: {len(renamed)}\n")
        f.write("\nNeeds a look:\n")
        for k, v in rep.items():
            f.write(f"\n{k}: {len(v)}\n" + "".join(f"  {x}\n" for x in v[:200]))
    if "--fix" in a:
        json.dump(ups, open(os.path.join(out, "updates.json"), "w"), ensure_ascii=False)
    print(open(os.path.join(out, "report.txt")).read()[:1500])


main()
