#!/usr/bin/env python3
"""validate.py cards.json [--markers] [--strict]

cards.json: [{"deck": "A::B::C", "text": "...", "extra": "...", "tags": [...]}]
With --markers the text and extra are drafting markers (see markers.py).
Prints every ERROR and WARN with the card index, then the batch distribution against
the style floors. Exit code 1 when any ERROR is found (or any WARN with --strict).
"""
import sys, re, json, html, collections
from markers import to_html, extra_html

CLOZE = re.compile(r"\{\{c(\d+)::(.*?)(?:::([^}]*))?\}\}", re.S)
GREEN, RED = "rgb(0, 176, 80)", "rgb(255, 0, 0)"
BANNED = [r"\bwill likely\b", r"\bprobably\b", r"^There (is|are)\b", r"^It is\b", r"\bin order to\b",
          r"\bis known as\b", r"\bis characterized by\b", r"\bthat\b", r"\bwhich\b"]


def strip_tags(s):
    return html.unescape(re.sub(r"<[^>]+>", "", s)).replace("\xa0", " ")


def word_count(answer):
    """Split on spaces, hyphens, and slashes; drop parentheticals; acronyms count once."""
    a = re.sub(r"\([^)]*\)", " ", strip_tags(answer))
    return len([w for w in re.split(r"[\s\-/]+", a) if w])


def rendered(text):
    return strip_tags(re.sub(r"<br\s*/?>", " ", CLOZE.sub(lambda m: m.group(2), text))).strip()


def check(card):
    err, warn = [], []
    t, e = card["text"], card.get("extra", "") or ""
    cl = list(CLOZE.finditer(t))
    r = rendered(t)
    is_list = bool(re.search(r":\s*(</b>)?\s*<br>\s*<br>", t))
    body_at = re.search(r"<br>\s*<br>", t).start() if is_list else len(t)
    if not cl:
        err.append("no cloze deletion")
    order = []
    for m in cl:
        n = int(m.group(1))
        if n not in order:
            order.append(n)
    if order != list(range(1, len(order) + 1)):
        err.append(f"cloze numbers out of reading order: {order}")
    if r.endswith("?"):
        err.append("phrased as a question")
    if r.endswith("."):
        warn.append("terminal period")
    if re.match(r"(A|An|A\(n\))\s", r):
        err.append("opens with an article; pluralize the subject or drop it")
    if r and r[0].islower():
        warn.append("not capitalized")
    if re.search(r"[–—]", t + e):
        err.append("en or em dash; use a plain hyphen")
    if re.search(r"<(ul|ol|li|table)\b", t):
        err.append("list or table markup; use <br> lines")
    if re.search(r"<(?![a-zA-Z/!])", t):
        err.append("bare '<'; write &lt;")
    if re.search(r"\b(a|an) \{\{c", t):
        err.append("article before a cloze leaks the answer; write a(n)")
    if re.search(r"a\(n\) (?!(<[^>]+>)*\{\{c)", t):
        warn.append("a(n) before an ordinary word; write a or an")
    if re.search(r"\b(over|under|above|below) (age )?(<[^>]+>|\{\{c\d+::)*\d", t, re.I):
        warn.append("word threshold before a number; use > or <")
    for b in BANNED:
        if re.search(b, r):
            warn.append(f"padding or hedge: /{b}/")
    nwords = len(r.split())
    if nwords > 20 and not is_list:
        warn.append(f"{nwords} words; ceiling is 20")
    for m in cl:
        ans, hint = m.group(2), (m.group(3) or "").strip()
        wc = word_count(ans)
        in_body = m.start() > body_at
        cm = re.fullmatch(r"(\d+) words?", hint)
        if cm:
            if wc == 1:
                err.append(f"word-count hint on a one-word answer: {strip_tags(ans)!r}")
            elif int(cm.group(1)) != wc:
                err.append(f"hint says {cm.group(1)} words, answer has {wc}: {strip_tags(ans)!r}")
        elif hint:
            cm2 = re.match(r"(\d+)-word ", hint)
            if cm2 and int(cm2.group(1)) != wc:
                err.append(f"compound hint count wrong ({wc} words): {strip_tags(ans)!r}")
            if not hint.endswith("?"):
                warn.append(f"hint without '?': {hint!r}")
            after = strip_tags(t[m.end():m.end() + 40]).strip().lower()
            cat = hint.rstrip("?").lower()
            if cat.isalpha() and re.match(rf"{re.escape(cat)}s?\b", after):
                warn.append(f"hint repeats the next word: {hint!r}")
        elif wc >= 2 and not re.fullmatch(r"[\d\s.,/\-]+", strip_tags(ans)):
            warn.append(f"multi-word answer without a hint: {strip_tags(ans)!r}")
        if not in_body and "<b>" not in ans and not re.search(r"<b>[^<]*$", t[:m.start()].split("</b>")[-1]):
            warn.append(f"answer not bold: {strip_tags(ans)!r}")
        if in_body and "<b>" in ans:
            warn.append(f"counted-list item is bold: {strip_tags(ans)!r}")
        if "color:" in hint:
            err.append("coloured hint")
    for m in re.finditer(r"<b>(.*?)</b>", t, re.S):
        if re.search(r"(?<![\w\-(])(the|The|a|an|An)(?![\w\-(])", strip_tags(m.group(1))):
            err.append(f"bolded article in {strip_tags(m.group(1))!r}; the, a, and an are never bold")
    for m in re.finditer(r'<span style="color: ([^"]+);">(.*?)</span>', t):
        if m.group(1) not in (GREEN, RED):
            warn.append(f"colour outside the palette: {m.group(1)}")
    if is_list and not re.match(r".*?\d", strip_tags(t[:body_at])):
        warn.append("counted list without the count in the stem")
    if e:
        if not e.startswith("<br>"):
            err.append("Extra does not open with <br>")
        if re.search(r"(?<!<br>)<img", e):
            err.append("image in Extra without <br> before it")
        if re.search(r"<img[^>]*\swidth=", e):
            warn.append("width attribute on an Extra image")
        srcs = re.findall(r'src="([^"]+)"', e)
        if len(srcs) != len(set(srcs)):
            err.append("duplicate image in Extra")
        if len(srcs) > 1:
            warn.append("several <img> tags in Extra; merge them into one image file")
        for s in srcs:
            hm = re.search(r"_h(\d+)\.", s)
            if hm and int(hm.group(1)) % 50:
                warn.append(f"image height not a multiple of 50: {s}")
        prose = re.sub(r"<img[^>]*>", "", e)
        if strip_tags(prose).strip() and not re.search(r"<(i|b)>", prose):
            warn.append("plain Extra text; prose is italic, mnemonic letters bold")
    return err, warn


def distribution(cards):
    n = len(cards) or 1
    groups = [len({m.group(1) for m in CLOZE.finditer(c["text"])}) for c in cards]
    cl = [m for c in cards for m in CLOZE.finditer(c["text"])]
    rows = [
        ("cloze groups per note", sum(groups) / n, ">= 1.35", lambda v: v >= 1.35),
        ("opens with a deletion %", 100 * sum(bool(re.match(r"(<[^>]+>)*\{\{c", c["text"])) for c in cards) / n, ">= 25", lambda v: v >= 25),
        ("clozes with a hint %", 100 * sum(bool(m.group(3)) for m in cl) / (len(cl) or 1), ">= 55", lambda v: v >= 55),
        ("notes with colour %", 100 * sum("color:" in c["text"] for c in cards) / n, ">= 15", lambda v: v >= 15),
        ("median rendered words", sorted(len(rendered(c["text"]).split()) for c in cards)[len(cards) // 2] if cards else 0, "9-12", lambda v: 7 <= v <= 14),
        ("inline comma lists %", 100 * sum(bool(re.search(r"\}\}, \{\{c\d+::[^}]*\}\},? and", c["text"])) for c in cards) / n, "<= 5", lambda v: v <= 5),
    ]
    return rows


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    cards = json.load(open(args[0]))
    if "--markers" in sys.argv:
        cards = [dict(c, text=to_html(c["text"]), extra=extra_html(c.get("extra", ""))) for c in cards]
    ne = nw = 0
    seen = collections.defaultdict(list)
    for i, c in enumerate(cards):
        err, warn = check(c)
        seen[rendered(c["text"]).lower()].append(i)
        for x in err:
            print(f"ERROR #{i}: {x}\n       {rendered(c['text'])[:110]}"); ne += 1
        for x in warn:
            print(f"WARN  #{i}: {x}\n       {rendered(c['text'])[:110]}"); nw += 1
    for k, v in seen.items():
        if len(v) > 1:
            print(f"ERROR duplicate cards {v}: {k[:90]}"); ne += 1
    print(f"\n{len(cards)} cards, {ne} errors, {nw} warnings\n")
    for name, v, floor, ok in distribution(cards):
        print(f"{'ok  ' if ok(v) else 'FAIL'} {name}: {v:.2f} (target {floor})")
    sys.exit(1 if ne or (nw and "--strict" in sys.argv) else 0)


if __name__ == "__main__":
    main()
