#!/usr/bin/env python3
"""table_prompts.py dump.json out.md [--exam "your exam or audience"] [--min 8]

For cards that still have no image, a compact reference table is the fallback. This writes
one paste-ready prompt per topic cluster (the last deck level) for an evidence tool you
trust (for example OpenEvidence, or a guideline-grounded assistant), and out.md.index.json
mapping each prompt to its note ids. Paste the answers back, correct them, then render
each table with render_table.py and push it to those notes with build_updates.py.
"""
import sys, re, json, collections
from ankiconnect import plain, images, text_field, extra_field

a = sys.argv[1:]
exam = a[a.index("--exam") + 1] if "--exam" in a else "board-exam"
small = int(a[a.index("--min") + 1]) if "--min" in a else 8
T, E = text_field(), extra_field()
need = [n for n in json.load(open(a[0])) if not images(n["fields"].get(E, "")) and "<img" not in n["fields"].get(T, "")]


def fact(n):
    t = plain(n["fields"][T]).replace("–", "-").replace("—", "-")
    t = re.sub(r":?\s*/\s*/\s*", ": ", t); t = re.sub(r"\s+/\s+", "; ", t)
    return re.sub(r"\s+", " ", t).strip()[:260]


REQ = f"""Requirements:
- Cover every fact listed below in a row or cell. Merge related facts into one row.
- Columns: Condition or scenario | Key number or cutoff | Management (first step, then next step) | High-yield pearl. Rename or drop a column if it does not fit the topic.
- Max 15 rows, short phrases only, no prose outside the table. If the facts fall into 2 clearly different subtopics, make 2 tables.
- Keep it at {exam} level. If a listed fact conflicts with current guidelines, keep the row, give the current value, mark it with an asterisk, and add a 1-line note under the table.
- Add up to 3 classic cutoffs or management steps for this topic that the list misses, marked (added)."""
by = collections.defaultdict(lambda: collections.defaultdict(list))
for n in need:
    p = n["deck"].split("::")
    by["::".join(p[:-1]) or p[-1]][p[-1]].append(n)
out, idx, k = [f"# Reference-table prompts\n\n{len(need)} cards without an image.\n"], [], 0
for ch in sorted(by):
    groups = sorted(((t, v) for t, v in by[ch].items() if len(v) >= small), key=lambda x: -len(x[1]))
    cur, names = [], []
    for t, v in sorted(((t, v) for t, v in by[ch].items() if len(v) < small), key=lambda x: -len(x[1])):
        if cur and len(cur) + len(v) > 30:
            groups.append((", ".join(names), cur)); cur, names = [], []
        cur = cur + v; names.append(t)
    if cur: groups.append((", ".join(names), cur))
    out.append(f"\n## {ch}\n")
    for t, v in groups:
        k += 1
        facts = list(dict.fromkeys(fact(x) for x in v))
        out.append(f"### {k}. {t} ({len(v)} cards)\n\n```\nMake one compact {exam}-level reference table on: {t}.\n{REQ}\nFacts to cover:\n"
                   + "\n".join(f"{i + 1}. {f}" for i, f in enumerate(facts)) + "\n```\n")
        idx.append({"prompt": k, "group": ch, "topic": t, "noteIds": [x["noteId"] for x in v]})
open(a[1], "w").write("\n".join(out))
json.dump(idx, open(a[1] + ".index.json", "w"))
print(k, "prompts for", len(need), "cards ->", a[1])
