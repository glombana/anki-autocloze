#!/usr/bin/env python3
"""match_images.py dump.json out_dir [--catalog figs/<slug>/catalog_*.json ...] [--reuse] [--top 3]

Proposes an image for every note whose Extra field has none. Two sources:
  --catalog  figure and table crops made by figcat.py (matched on their captions)
  --reuse    images already in the deck (matched on the text of the cards that carry them)

Lexical matching is only a shortlist: expect 25-50% precision. Read out_dir/judge.txt,
keep the candidates that truly illustrate the card, and write accept.json for
build_updates.py. Never push unjudged matches.
"""
import sys, os, re, json, glob, collections
from sklearn.feature_extraction.text import TfidfVectorizer
from ankiconnect import plain, cloze_answers, images, text_field, extra_field

STOP = set("""a an the of to in on at by for with and or is are was be as from that this these those it its into than then most more
less after before during over under between within without per not no if when which who can may should must will does do has have had
also only both each all any such other same very via due but so their there they one two three four five word words type types use used
common commonly patient patients often usually typically associated include includes including cause causes caused treatment treated
occur occurs first second line next best step likely present presents left right anterior posterior superior inferior medial lateral
upper lower proximal distal high low increased decreased figure table fig""".split())


def stem(w):
    if len(w) > 4 and w.endswith("ies"): return w[:-3] + "y"
    if len(w) > 3 and w.endswith("s") and not w.endswith(("ss", "is", "us")): return w[:-1]
    return w


def toks(s):
    ws = [stem(w) for w in re.findall(r"[a-z][a-z0-9]*|[0-9]+", s.lower().replace("-", " "))]
    ws = [w for w in ws if w not in STOP and len(w) > 1]
    return ws + [a + "_" + b for a, b in zip(ws, ws[1:])]


def main():
    a = sys.argv[1:]
    dump, out = a[0], a[1]
    top = int(a[a.index("--top") + 1]) if "--top" in a else 3
    cats = []
    if "--catalog" in a:
        i = a.index("--catalog") + 1
        while i < len(a) and not a[i].startswith("--"):
            cats += glob.glob(a[i]); i += 1
    os.makedirs(out, exist_ok=True)
    notes = json.load(open(dump))
    T, E = text_field(), extra_field()
    for n in notes:
        n["plain"] = plain(n["fields"].get(T, ""))
        n["imgs"] = images(n["fields"].get(E, ""))
        n["key"] = " ".join(cloze_answers(n["fields"].get(T, "")))
    need = [n for n in notes if not n["imgs"] and "<img" not in n["fields"].get(T, "")]
    docs = []  # (source, ref, label text, display caption)
    for c in cats:
        slug_dir = os.path.dirname(c)
        for x in json.load(open(c)):
            docs.append(("catalog", os.path.join(slug_dir, x["file"]), x["caption"], x["caption"][:160]))
    if "--reuse" in a:
        hosts = collections.defaultdict(list)
        for n in notes:
            for f in n["imgs"]:
                hosts[f].append(n["plain"])
        for f, texts in hosts.items():
            docs.append(("reuse", f, " ".join(texts), "on: " + texts[0][:140]))
    if not docs or not need:
        print("nothing to match: notes without image", len(need), "| image documents", len(docs)); return
    vec = TfidfVectorizer(analyzer=toks, sublinear_tf=True)
    D = vec.fit_transform([d[2] for d in docs])
    Q = vec.transform([n["plain"] + " " + n["key"] for n in need])  # cloze answers count twice
    S = (Q @ D.T).tocsr()
    res, lines = [], []
    for r, n in enumerate(need):
        row = S.getrow(r)
        order = sorted(zip(row.indices, row.data), key=lambda t: -t[1])[:top]
        cands = [{"source": docs[j][0], "ref": docs[j][1], "caption": docs[j][3], "score": round(float(s), 3)}
                 for j, s in order if s >= 0.08]
        if not cands:
            continue
        res.append({"noteId": n["noteId"], "deck": n["deck"], "text": n["plain"], "cands": cands})
        lines.append(f"[{len(res) - 1}] {n['noteId']} | {n['deck'].split('::')[-1]} | {n['plain'][:150]}")
        for k, c in enumerate(cands):
            lines.append(f"    {'abc'[k] if k < 3 else k}) {c['score']:.2f} {c['source']} {os.path.basename(c['ref'])} :: {c['caption']}")
    json.dump(res, open(os.path.join(out, "candidates.json"), "w"), ensure_ascii=False)
    open(os.path.join(out, "judge.txt"), "w").write("\n".join(lines) + "\n")
    print("notes without image", len(need), "| image documents", len(docs), "| notes with candidates", len(res))
    print("read", os.path.join(out, "judge.txt"), "and write accept.json: {\"<noteId>\": {\"figs\": [\"<ref>\", ...], \"hook\": \"optional\"}}")


main()
