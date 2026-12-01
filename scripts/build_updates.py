#!/usr/bin/env python3
"""build_updates.py dump.json accept.json out_dir

accept.json: {"<noteId>": {"figs": ["<path to a crop>" or "<media file already in Anki>", ...],
                           "hook": "optional one-line comment"}}
Builds out_dir/media/*.webp and out_dir/updates.json for push_fields.py.

Layout rules it enforces:
  - New Extra = old Extra + <br><i>hook</i> + <br><img src="...">, never an image flush at the top
  - at most 2 figures per note, stitched into ONE image file (20 px white gap), row <= 1200 px wide
  - tables and dense figures (algorithms, criteria, scores) are never stitched
  - heights are multiples of 50 px: figures 350-500, tables and dense figures up to 600; no upscaling
  - a hook the card already states is dropped; a note that already has an image is skipped
"""
import sys, os, re, json, html, glob
from PIL import Image
from ankiconnect import plain, images, text_field, extra_field

DENSE = re.compile(r"(?i)algorithm|protocol|guideline|pathway|management of|approach to|criteria|score|classification")
ZOOM = 2.5  # figcat.py render scale


def round50(x): return max(50, int(round(x / 50.0)) * 50)


def captions(paths):
    cap = {}
    for d in {os.path.dirname(p) for p in paths}:
        for c in glob.glob(os.path.join(d, "catalog_*.json")):
            for x in json.load(open(c)):
                cap[os.path.join(d, x["file"])] = x
    return cap


def target_h(im, meta):
    w, h = im.size
    dense = bool(meta) and (meta["kind"] == "table" or bool(DENSE.search(meta["caption"][:200])))
    native = h / ZOOM if meta else h
    if dense:
        t = min(600, max(350, round50(native * 1.5)))
    else:
        t = min(500, max(350, round50(native)))
    while t > 250 and t * w / h > 1100: t -= 50
    while t > h and t > 50: t -= 50  # never upscale
    return t, dense


def base(p): return re.sub(r"_p\d+(_\d+)?$", "", os.path.splitext(os.path.basename(p))[0])


def main():
    dump, accept, out = sys.argv[1:4]
    os.makedirs(os.path.join(out, "media"), exist_ok=True)
    notes = {n["noteId"]: n for n in json.load(open(dump))}
    acc = json.load(open(accept))
    T, E = text_field(), extra_field()
    cap = captions([f for v in acc.values() for f in v.get("figs", []) if os.path.exists(f)])
    made, ups = {}, []

    def make(figs):
        key = tuple(figs)
        if key in made: return made[key]
        if not os.path.exists(figs[0]):  # an image already in the collection: reference it as is
            made[key] = figs[0]; return figs[0]
        if re.search(r"_h\d+(_v\d+)?\.webp$", figs[0]):  # already rendered at its final height (render_table.py)
            import shutil
            name = os.path.basename(figs[0])
            if os.path.abspath(figs[0]) != os.path.abspath(os.path.join(out, "media", name)):
                shutil.copy(figs[0], os.path.join(out, "media", name))
            made[key] = name; return name
        ims = [Image.open(f).convert("RGB") for f in figs if os.path.exists(f)]
        th = [target_h(im, cap.get(f)) for im, f in zip(ims, figs)]
        if len(ims) > 1 and (any(d for _, d in th) or sum(im.width / im.height * 350 for im in ims) + 20 > 1200):
            ims, th, figs = ims[:1], th[:1], figs[:1]
        if len(ims) == 1:
            h = th[0][0]
            im = ims[0].resize((round(ims[0].width * h / ims[0].height), h), Image.LANCZOS)
            name = f"{base(figs[0])}_h{h}.webp"
        else:
            h = min(500, max(t for t, _ in th), min(i.height for i in ims) // 50 * 50)
            tw = lambda hh: sum(i.width / i.height * hh for i in ims) + 20
            while h > 350 and tw(h) > 1200: h -= 50
            parts = [i.resize((round(i.width * h / i.height), h), Image.LANCZOS) for i in ims]
            im = Image.new("RGB", (sum(p.width for p in parts) + 20, h), "white")
            x = 0
            for p in parts: im.paste(p, (x, 0)); x += p.width + 20
            name = "_".join(base(f) for f in figs) + f"_h{h}.webp"
        im.save(os.path.join(out, "media", name), "WEBP", quality=90, method=6)
        made[key] = name
        return name

    skipped = 0
    for nid, v in acc.items():
        n = notes.get(int(nid))
        if not n or images(n["fields"].get(E, "")) or not v.get("figs"):
            skipped += 1; continue
        name = make(v["figs"][:2])
        old = n["fields"].get(E, "")
        hook = (v.get("hook") or "").strip().replace("–", "-").replace("—", "-")
        if hook:
            ht = {w for w in re.findall(r"[a-z0-9]+", hook.lower()) if len(w) > 3}
            tt = set(re.findall(r"[a-z0-9]+", (plain(n["fields"].get(T, "")) + " " + plain(old)).lower()))
            if ht and len(ht & tt) / len(ht) >= 0.6: hook = ""
        head = old.rstrip()
        if head == "<br>": head = ""
        new = head + (f"<br><i>{html.escape(hook, quote=False)}</i>" if hook else "") + f'<br><img src="{name}">'
        ups.append({"noteId": int(nid), "field": E, "old": old, "new": new})
    json.dump(ups, open(os.path.join(out, "updates.json"), "w"), ensure_ascii=False)
    print("updates", len(ups), "| new image files", len(os.listdir(os.path.join(out, "media"))), "| skipped", skipped)
    print("contact-sheet the media folder and look at every crop before pushing")


main()
