#!/usr/bin/env python3
"""Drafting markers -> card HTML.

  *text*               <b>text</b>
  {c1::ans}            {{c1::<b>ans</b>}}
  {c1::ans::hint}      {{c1::<b>ans</b>::hint}}
  {c1g::ans::hint}     answer in the green span (affirmative, present, upward pole)
  {c1r::ans::hint}     answer in the red span (negated, absent, downward pole)
  {c1n::ans::hint}     answer NOT bolded (counted-list items)
  [g]text[/g] [r]text[/r]   colour in the stem
  <br><br> after a counted-list stem and <br> between its items are written literally

Comparison operators are escaped for you: write > < and they become &gt; &lt;.
"""
import re, sys, json

GREEN = 'rgb(0, 176, 80)'
RED = 'rgb(255, 0, 0)'


def _span(colour, inner):
    return f'<span style="color: {colour};">{inner}</span>'


def to_html(m):
    m = m.replace("–", "-").replace("—", "-")
    pat = re.compile(r"\{c(\d+)([grn]?)::(.*?)(?:::(.*?))?\}(?!\})", re.S)
    # protect clozes, convert the stem, then put clozes back
    clozes = []
    def keep(mo):
        clozes.append(mo)
        return f"\x00{len(clozes) - 1}\x00"
    stem = pat.sub(keep, m)
    stem = stem.replace(">=", "≥").replace("<=", "≤")
    stem = re.sub(r"(?<![<\w/\"])>", "&gt;", stem)
    stem = re.sub(r"<(?![a-z/])", "&lt;", stem)
    stem = re.sub(r"\[g\](.*?)\[/g\]", lambda x: _span(GREEN, x.group(1)), stem, flags=re.S)
    stem = re.sub(r"\[r\](.*?)\[/r\]", lambda x: _span(RED, x.group(1)), stem, flags=re.S)
    stem = re.sub(r"\*(.+?)\*", r"<b>\1</b>", stem, flags=re.S)
    def back(mo):
        c = clozes[int(mo.group(1))]
        num, flag, ans, hint = c.group(1), c.group(2), c.group(3), c.group(4)
        ans = ans.replace("<", "&lt;").replace(">", "&gt;") if not re.search(r"<[a-z/]", ans) else ans
        if flag == "n":
            inner = ans
        elif flag == "g":
            inner = _span(GREEN, f"<b>{ans}</b>")
        elif flag == "r":
            inner = _span(RED, f"<b>{ans}</b>")
        else:
            inner = f"<b>{ans}</b>"
        return "{{c%s::%s%s}}" % (num, inner, f"::{hint}" if hint else "")
    return re.sub(r"\x00(\d+)\x00", back, stem)


def extra_html(e):
    """Extra: opens with a blank line, prose italic, *x* bold for mnemonic letters."""
    e = (e or "").strip().replace("–", "-").replace("—", "-")
    if not e:
        return ""
    if re.search(r"<(i|b|img|br)\b", e):
        return e if e.startswith("<br>") else "<br>" + e
    lines = [l.strip() for l in e.split("\n") if l.strip()]
    conv = []
    for l in lines:
        if "*" in l:
            conv.append(re.sub(r"\*(.+?)\*", r"<b>\1</b>", l))
        else:
            conv.append(f"<i>{l}</i>")
    return "<br>" + "<br>".join(conv)


if __name__ == "__main__":
    cards = json.load(open(sys.argv[1]))
    for c in cards:
        c["text"] = to_html(c["text"])
        c["extra"] = extra_html(c.get("extra", ""))
    json.dump(cards, open(sys.argv[2], "w"), ensure_ascii=False, indent=1)
    print(len(cards), "cards converted ->", sys.argv[2])
